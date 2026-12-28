"""Comprehensive tests for sebald_carriers, body boundaries, Custom Cover, and AAD."""

from __future__ import annotations

import random
from pathlib import Path
from unittest.mock import patch

import pytest

import sebald_core.stego as stego_mod
from sebald_carriers import (
    CARRIERS_BY_ID,
    CARRIERS_BY_SLUG,
    encode_with_carrier,
    list_carriers,
    resolve_carrier,
)
from sebald_carriers.custom import CustomCoverCarrier
from sebald_core.crypto import (
    ALLOWED_DECODE_CARRIER_IDS,
    ALLOWED_ENCODE_CARRIER_IDS,
    CARRIER_CORRESPONDENCE,
    CARRIER_CULINARY,
    CARRIER_CUSTOM_COVER,
    CARRIER_FIELD_LOG,
    CARRIER_MANIFEST,
    CARRIER_NEUTRAL_PROSE,
    CARRIER_PLAYBILL,
    PREAMBLE_BYTES,
    PROTOCOL_VERSION,
    PROTOCOL_VERSION_V1,
    PROTOCOL_VERSION_V2,
)
from sebald_core.errors import (
    VERIFICATION_FAILED_MESSAGE,
    BudgetError,
    ConfigError,
    SebaldVerificationError,
)
from sebald_core.lexicon import load_lexicon, load_lexicon_v2
from sebald_core.stego import (
    decode_dispatch,
    encode_dispatch,
    pack_bytes_to_slots,
    preamble_positions,
    unpack_slots_to_bytes,
)
from sebald_core.tokenize import (
    BODY_END_MARKER,
    BODY_START_MARKER,
    extract_dispatch_body,
    normalize_cover_text,
    tokenize,
    tokenize_with_spans,
)

_EXPECTED_IDS = frozenset({
    CARRIER_NEUTRAL_PROSE,
    CARRIER_CORRESPONDENCE,
    CARRIER_FIELD_LOG,
    CARRIER_PLAYBILL,
    CARRIER_CULINARY,
    CARRIER_MANIFEST,
    CARRIER_CUSTOM_COVER,
})


def _make_cover_prose(word_count: int) -> str:
    base = (
        "The harbour office kept quiet records throughout the wet autumn season. "
        "Brass lamps illuminated every wooden cabinet, while clerks reviewed "
        "well\u2014worn ledgers and didn\u2019t hurry past a single marginal note! "
        "Outside, \u201cfog\u201d drifted past the \ufb01ne iron railing near pier four. "
    )
    chunks: list[str] = []
    while len(tokenize(" ".join(chunks))) < word_count:
        chunks.append(base)
    return "\n\n".join(chunks)


def test_registry_and_allowlists_cover_all_carriers() -> None:
    assert ALLOWED_ENCODE_CARRIER_IDS == _EXPECTED_IDS
    assert ALLOWED_DECODE_CARRIER_IDS == _EXPECTED_IDS
    assert set(CARRIERS_BY_ID.keys()) == _EXPECTED_IDS
    assert len(list_carriers()) == 7
    for carrier in list_carriers():
        info = carrier.info
        assert resolve_carrier(info.slug) is carrier
        assert resolve_carrier(info.slug.upper()) is carrier
        assert resolve_carrier(f"0x{info.carrier_id:02x}") is carrier
        assert resolve_carrier(f"0X{info.carrier_id:02X}") is carrier
        assert CARRIERS_BY_SLUG[info.slug] is carrier
        assert info.name
        assert info.description
        assert info.aesthetic_tags

    with pytest.raises(ConfigError):
        resolve_carrier("nonexistent")
    with pytest.raises(ConfigError):
        resolve_carrier("0x99")
    with pytest.raises(ConfigError):
        resolve_carrier("0xzz")


def test_neutral_carrier_remains_unframed_for_sprint1_compat(fast_kdf: None) -> None:
    res = encode_with_carrier("sprint one check", "slate-ink-key", format_selector="neutral", rng=random.Random(11))
    assert res.carrier_id == CARRIER_NEUTRAL_PROSE
    assert BODY_START_MARKER not in res.dispatch_text
    assert BODY_END_MARKER not in res.dispatch_text
    decoded = decode_dispatch(res.dispatch_text, "slate-ink-key")
    assert decoded.plaintext == "sprint one check"
    assert decoded.preamble.carrier_id == CARRIER_NEUTRAL_PROSE


def test_encode_dispatch_renderer_guard_rejects_non_neutral_without_renderer(fast_kdf: None) -> None:
    with pytest.raises(ConfigError):
        encode_dispatch("guarded", "brass-key", carrier_id=CARRIER_CORRESPONDENCE)
    with pytest.raises(ConfigError):
        encode_dispatch("guarded", "brass-key", carrier_id=CARRIER_CUSTOM_COVER)


@pytest.mark.parametrize(
    ("slug", "expected_id", "expect_framed"),
    [
        ("neutral", CARRIER_NEUTRAL_PROSE, False),
        ("correspondence", CARRIER_CORRESPONDENCE, True),
        ("field-log", CARRIER_FIELD_LOG, True),
        ("playbill", CARRIER_PLAYBILL, True),
        ("culinary", CARRIER_CULINARY, True),
        ("manifest", CARRIER_MANIFEST, True),
        ("custom", CARRIER_CUSTOM_COVER, False),
    ],
)
def test_all_carriers_roundtrip_and_copypaste_mutations(
    fast_kdf: None,
    slug: str,
    expected_id: int,
    expect_framed: bool,
) -> None:
    plaintext = "Audit at pier seven before dawn."
    passphrase = "north-ridge-lantern"
    cover_text = _make_cover_prose(600) if slug == "custom" else None

    res = encode_with_carrier(
        plaintext,
        passphrase,
        format_selector=slug,
        cover_text=cover_text,
        rng=random.Random(42),
    )
    assert res.carrier_id == expected_id
    expected_version = PROTOCOL_VERSION_V1 if slug == "custom" else PROTOCOL_VERSION_V2
    assert res.version == expected_version
    assert (BODY_START_MARKER in res.dispatch_text) is expect_framed
    assert (BODY_END_MARKER in res.dispatch_text) is expect_framed

    # 1. Exact full-document decode
    dec_full = decode_dispatch(res.dispatch_text, passphrase)
    assert dec_full.plaintext == plaintext
    assert dec_full.preamble.carrier_id == expected_id
    assert dec_full.preamble.version == expected_version

    # 2. Body-only paste decode (for framed carriers)
    if expect_framed:
        body_only = extract_dispatch_body(res.dispatch_text)
        assert "V.F.D." not in body_only
        dec_body = decode_dispatch(body_only, passphrase)
        assert dec_body.plaintext == plaintext
        assert dec_body.preamble.carrier_id == expected_id

    # 3. CRLF, tabs, em-dashes on markers, smart quotes, ALL-CAPS, Title Case
    mutated = res.dispatch_text.replace("\n", "\r\n").replace("---", "\u2014\u2014\u2014")
    assert decode_dispatch(mutated, passphrase).plaintext == plaintext
    assert decode_dispatch(mutated.upper(), passphrase).plaintext == plaintext
    assert decode_dispatch(mutated.title(), passphrase).plaintext == plaintext

    # 4. Smart quotes and em-dashes wrapping codeword tokens inside body
    body_text = extract_dispatch_body(res.dispatch_text)
    slot_set = set(res.preamble_positions) | set(res.payload_positions)
    spans = tokenize_with_spans(normalize_cover_text(body_text))
    decorated = normalize_cover_text(body_text)
    for idx in sorted(slot_set, reverse=True):
        sp = spans[idx]
        word = decorated[sp.start : sp.end]
        decorated = decorated[: sp.start] + f"\u201c{word.upper()},\u201d\u2014" + decorated[sp.end :]
    if expect_framed:
        decorated = f"Header Note\r\n{BODY_START_MARKER}\r\n{decorated}\r\n{BODY_END_MARKER}\r\nFooter Note"
    assert decode_dispatch(decorated, passphrase).plaintext == plaintext


@pytest.mark.parametrize(
    "bad_framed",
    [
        f"Header\n{BODY_START_MARKER}\nword one two",  # missing end
        f"word one two\n{BODY_END_MARKER}\nFooter",  # missing begin
        f"{BODY_END_MARKER}\nword one two\n{BODY_START_MARKER}",  # reversed
        f"{BODY_START_MARKER}\n{BODY_START_MARKER}\nword\n{BODY_END_MARKER}",  # duplicate begin
        f"{BODY_START_MARKER}\nword\n{BODY_END_MARKER}\n{BODY_END_MARKER}",  # duplicate end
    ],
)
def test_malformed_boundary_markers_raise_unified_error(bad_framed: str) -> None:
    with pytest.raises(SebaldVerificationError) as exc_info:
        extract_dispatch_body(bad_framed)
    assert str(exc_info.value) == VERIFICATION_FAILED_MESSAGE


def test_tokenize_with_spans_nfkc_and_invisible_parity() -> None:
    samples = [
        "The \ufb01ne caf\u00e9\u2014ledger arrived\uff0dlate!",
        "e\u0301tude \u200bwith\u00ad soft\ufeff hyphens and \u201cdon\u2019t\u201d quotes.",
        "UPPER\u2013CASE  \t\r\n  mixed--words ... *** \u2014",
        "",
        "   ... \u2014   ",
    ]
    for sample in samples:
        spans = tokenize_with_spans(sample)
        assert [s.token for s in spans] == tokenize(sample)
        cleaned = normalize_cover_text(sample)
        for sp in spans:
            assert 0 <= sp.start < sp.end <= len(cleaned)


def test_custom_cover_budget_shortfall_and_missing_cover(fast_kdf: None) -> None:
    with pytest.raises(ConfigError):
        encode_with_carrier("hello", "key-pass", format_selector="custom", cover_text=None)

    with pytest.raises(ConfigError):
        encode_with_carrier("hello", "key-pass", format_selector="neutral", cover_text="extra cover")

    # Empty cover text reports available_words=0 and required_words > 0
    with pytest.raises(BudgetError) as empty_exc:
        encode_with_carrier("hello", "key-pass", format_selector="custom", cover_text="")
    msg = str(empty_exc.value)
    assert "available_words=0" in msg
    assert "required_words=" in msg

    # Short cover text reports exact shortfall
    short_cover = " ".join(["ledger"] * 40)
    with pytest.raises(BudgetError) as short_exc:
        encode_with_carrier("hello", "key-pass", format_selector="custom", cover_text=short_cover)
    assert "available_words=40" in str(short_exc.value)
    assert "required_words=" in str(short_exc.value)


def test_custom_cover_preserves_capitalization_and_punctuation() -> None:
    carrier = CustomCoverCarrier()
    cover = "Alpha BRAVO, \u201ccharlie\u201d\u2014delta \ufb01ne."
    woven = carrier.render({0: "lantern", 1: "anchor", 2: "harbor", 4: "folio"}, cover_text=cover)
    assert woven == "Lantern ANCHOR, \u201charbor\u201d\u2014delta folio."
    assert BODY_START_MARKER not in woven
    assert "V.F.D." not in woven


def test_aad_rejects_tampered_carrier_id_in_preamble(fast_kdf: None) -> None:
    res = encode_with_carrier("aad carrier check", "obsidian-key", format_selector="correspondence")
    assert res.version == PROTOCOL_VERSION_V2
    body = extract_dispatch_body(res.dispatch_text)
    cleaned = normalize_cover_text(body)
    spans = tokenize_with_spans(cleaned)

    pre_pos = preamble_positions()
    words = load_lexicon_v2()
    word_to_idx = {w: i for i, w in enumerate(words)}

    pre_slots = [word_to_idx[spans[p].token] for p in pre_pos]
    raw = bytearray(unpack_slots_to_bytes(pre_slots, PREAMBLE_BYTES))
    assert raw[0] == PROTOCOL_VERSION_V2
    assert raw[2] == CARRIER_CORRESPONDENCE
    # Change authenticated carrier_id from 0x01 to 0x02 (both valid allowlisted carriers).
    raw[2] = CARRIER_FIELD_LOG
    tampered_slots = pack_bytes_to_slots(bytes(raw))

    tampered = cleaned
    for pos, slot_idx in sorted(zip(pre_pos, tampered_slots, strict=True), reverse=True):
        sp = spans[pos]
        tampered = tampered[: sp.start] + words[slot_idx] + tampered[sp.end :]

    with pytest.raises(SebaldVerificationError) as exc_info:
        decode_dispatch(tampered, "obsidian-key")
    assert str(exc_info.value) == VERIFICATION_FAILED_MESSAGE


def test_pre_kdf_rejects_unknown_carrier_0x99_without_calling_kdf() -> None:
    for ver, words in (
        (PROTOCOL_VERSION_V1, load_lexicon()),
        (PROTOCOL_VERSION_V2, load_lexicon_v2()),
    ):
        bad_raw = bytes((ver, 0x00, 0x99)) + b"\x00" * 16
        bad_slots = pack_bytes_to_slots(bad_raw)
        tokens = ["ledger"] * 120
        for pos, s_idx in zip(preamble_positions(), bad_slots, strict=True):
            tokens[pos] = words[s_idx]
        crafted_text = " ".join(tokens)

        with patch.object(stego_mod, "derive_root_key") as kdf_spy:
            with pytest.raises(SebaldVerificationError) as exc_info:
                decode_dispatch(crafted_text, "any-pass")
            assert str(exc_info.value) == VERIFICATION_FAILED_MESSAGE
            kdf_spy.assert_not_called()


def test_custom_cover_rejects_version_0x21(fast_kdf: None) -> None:
    with pytest.raises(ConfigError):
        encode_with_carrier(
            "blocked",
            "key-pass",
            format_selector="custom",
            cover_text=_make_cover_prose(500),
            version=PROTOCOL_VERSION_V2,
        )


def test_carrier_negative_constraint_audit() -> None:
    banned_terms = (
        "baudelaire",
        "snicket",
        "lemony",
        "olaf",
        "quagmire",
        "volunteer fire department",
        "very fancy doilies",
        "verifiably",
    )
    carrier_dir = Path(__file__).resolve().parent.parent / "src" / "sebald_carriers"
    py_files = sorted(carrier_dir.glob("*.py"))
    assert len(py_files) >= 8
    for py_file in py_files:
        text = py_file.read_text(encoding="utf-8").lower()
        for term in banned_terms:
            assert term not in text, f"Forbidden term {term!r} found in {py_file.name}"
