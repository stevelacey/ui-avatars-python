import hashlib
import re
from urllib.parse import parse_qs, unquote, urlsplit

from pytest import mark, raises

from ui_avatars import Avatars, avatars


def test_instance_requires_name_or_email():
    with raises(ValueError, match="requires at least one"):
        Avatars().build()


def test_build_url_omits_none_values():
    assert Avatars().build_url("https://example.com/", a=None, b="two words") == (
        "https://example.com/?b=two%20words"
    )


def test_all_colors_are_valid_hex_triples():
    assert Avatars.COLORS
    for color in Avatars.COLORS:
        assert re.fullmatch(r"#[0-9a-f]{6}", color)


def test_all_colors_are_unique():
    assert len(Avatars.COLORS) == len(set(Avatars.COLORS))


def test_default_instance_uses_the_default_palette():
    assert Avatars().colors == Avatars.COLORS


def test_custom_colors_are_used_instead_of_the_default_palette(name):
    avatars = Avatars(colors=["000000"])
    url = avatars.build(name=name)
    assert "/000000/" in url


def test_hash_prefixed_colors_are_stripped_before_building_the_url(name):
    avatars = Avatars(colors=["#000000"])
    url = avatars.build(name=name)
    assert "/000000/" in url
    assert "#" not in url


def test_shorthand_hex_colors_are_expanded_to_six_digits(name):
    avatars = Avatars(colors=["#fff"])
    url = avatars.build(name=name)
    assert "/ffffff33/ffffff/" in url


def test_shorthand_hex_colors_do_not_crash_the_png_path(name, email):
    avatars = Avatars(colors=["#fff"])
    url = unquote(avatars.build(name=name, email=email))
    assert "rgba(255,255,255,0.2)" in url
    assert "/ffffff/" in url


def test_shorthand_hex_works_in_tuple_color_entries(name):
    avatars = Avatars(colors=[("#fff", "#f00")])
    url = avatars.build(name=name)
    assert "/ffffff33/ff0000/" in url


def test_custom_colors_list_is_copied_not_referenced():
    colors = ["000000", "ffffff"]
    avatars = Avatars(colors=colors)
    colors.append("123456")
    assert avatars.colors == ["000000", "ffffff"]


def test_tuple_color_entries_pick_background_and_text_independently(name):
    avatars = Avatars(colors=[("#fee2e2", "#ef4444")])
    url = avatars.build(name=name)
    background, text = re.search(
        r"/([0-9a-f]{6})[0-9a-f]{2}/([0-9a-f]{6})/2/", url
    ).groups()
    assert background == "fee2e2"
    assert text == "ef4444"


def test_tuple_color_entries_still_apply_alpha_to_the_background(name):
    avatars = Avatars(colors=[("#fee2e2", "#ef4444")])
    url = avatars.build(name=name)
    # default alpha 0.2 * 255 = 51 = 0x33
    assert "/fee2e233/ef4444/" in url


def test_tuple_color_entries_can_be_made_fully_opaque_via_alpha(name):
    avatars = Avatars(colors=[("#fee2e2", "#ef4444")], alpha=1)
    url = avatars.build(name=name)
    assert "/fee2e2/ef4444/" in url


def test_opaque_single_color_keeps_the_text_the_same_hue(name):
    avatars = Avatars(colors=["#ef4444"], alpha=1)
    url = avatars.build(name=name)
    assert "/ef4444/ef4444/" in url


def test_font_color_overrides_the_palette_derived_text_color(name):
    avatars = Avatars(colors=[("#fee2e2", "#ef4444")])
    url = avatars.build(name=name, font_color="#fff")
    assert "/ffffff/" in url
    assert "ef4444" not in url


def test_font_color_overrides_regardless_of_alpha(name):
    avatars = Avatars(colors=["#ef4444"], alpha=1)
    url = avatars.build(name=name, font_color="#000")
    assert "/ef4444/000000/" in url


def test_configure_sets_a_persistent_font_color_override(name):
    avatars = Avatars(colors=[("#fee2e2", "#ef4444")]).configure(font_color="#fff")
    url = avatars.build(name=name)
    assert "/ffffff/" in url
    assert "ef4444" not in url


def test_background_overrides_the_palette_derived_background(name):
    avatars = Avatars(colors=[("#fee2e2", "#ef4444")])
    url = avatars.build(name=name, background="#000", alpha=1)
    assert "/000000/ef4444/" in url


def test_configure_sets_a_persistent_background_override(name):
    avatars = Avatars(alpha=1).configure(background="#000000")
    ada = avatars.build(name=name)
    grace = avatars.build(name="Grace Hopper")
    assert "/000000/" in ada
    assert "/000000/" in grace
    assert ada.split("/000000/")[1] != grace.split("/000000/")[1]


def test_tuple_color_entries_apply_alpha_on_the_png_path_too(name, email):
    avatars = Avatars(colors=[("#fee2e2", "#ef4444")])
    url = unquote(avatars.build(name=name, email=email))
    assert "rgba(254,226,226,0.2)" in url
    assert "/ef4444/" in url


def test_colors_list_can_mix_plain_hex_and_tuple_entries(name):
    avatars = Avatars(colors=["#3b82f6", ("#fee2e2", "#ef4444")])
    url = avatars.build(name=name)
    assert any(color in url for color in ("3b82f6", "fee2e2"))


def test_separate_instances_do_not_share_configuration(name):
    red_only = Avatars(colors=["ff0000"])
    blue_only = Avatars(colors=["0000ff"])
    assert "/ff0000/" in red_only.build(name=name)
    assert "/0000ff/" in blue_only.build(name=name)


def test_custom_size_appears_in_the_ui_avatars_url(name):
    avatars = Avatars(size=256)
    url = avatars.build(name=name)
    assert "/256/" in url


def test_custom_size_is_passed_through_to_gravatars_s_param(name, email):
    avatars = Avatars(size=256)
    url = avatars.build(name=name, email=email)
    assert url.startswith("https://www.gravatar.com/avatar/")
    assert "?s=256&d=" in url


def test_default_size_is_128():
    assert Avatars().size == 128


def test_default_host_is_none():
    assert Avatars().host is None


def test_default_proxy_is_none():
    assert Avatars().proxy is None


def test_default_region_is_none():
    assert Avatars().region is None


def test_default_ui_avatars_host_is_used(name):
    url = Avatars().build(name=name)
    assert url.startswith("https://ui-avatars.com/api/")


def test_region_selects_the_ui_avatars_host(name):
    url = Avatars().build(name=name, region="eu")
    assert url.startswith("https://eu.ui-avatars.com/api/")


def test_na_region_selects_the_ui_avatars_host(name):
    url = Avatars().build(name=name, region="na")
    assert url.startswith("https://na.ui-avatars.com/api/")


def test_unknown_region_raises(name):
    with raises(ValueError, match="unknown region"):
        Avatars().build(name=name, region="notaregion")


def test_custom_host_without_a_scheme_defaults_to_https(name):
    url = Avatars().build(name=name, host="avatars.example.com")
    assert url.startswith("https://avatars.example.com/api/")


def test_custom_host_keeps_an_explicit_scheme(name):
    url = Avatars().build(name=name, host="https://avatars.example.com")
    assert url.startswith("https://avatars.example.com/api/")


def test_custom_host_is_used_for_email_fallback(name, email):
    url = Avatars().build(
        name=name,
        email=email,
        host="https://avatars.example.com",
    )
    assert "https://avatars.example.com/api/" in unquote(url)


def test_custom_host_takes_precedence_over_region(name):
    url = Avatars().build(
        name=name,
        host="https://avatars.example.com",
        region="eu",
    )
    assert url.startswith("https://avatars.example.com/api/")
    assert "eu.ui-avatars.com" not in url


def test_unknown_host_raises(name):
    with raises(ValueError, match="unknown host"):
        Avatars().build(name=name, host="notarehost")


@mark.parametrize(
    ("value", "expected"),
    [
        ("localhost", "https://localhost"),
        ("localhost:3000", "https://localhost:3000"),
        ("http://localhost:3000", "http://localhost:3000"),
    ],
)
def test_localhost_is_allowed_without_a_dot(name, email, value, expected):
    assert Avatars().build(name=name, host=value).startswith(f"{expected}/api/")
    assert (
        Avatars()
        .build(name=name, mask="hexagon", proxy=value)
        .startswith(f"{expected}/?url=")
    )
    assert (
        Avatars()
        .build(name=name, email=email, source=value)
        .startswith(f"{expected}/avatar/")
    )


@mark.parametrize("value", ["gravtar", "http://gravtar", "notlocalhost:3000"])
def test_other_dotless_values_still_raise(name, email, value):
    with raises(ValueError, match="unknown host"):
        Avatars().build(name=name, host=value)
    with raises(ValueError, match="unknown proxy"):
        Avatars().build(name=name, proxy=value)
    with raises(ValueError, match="unknown source"):
        Avatars().build(name=name, email=email, source=value)


def test_default_wsrv_proxy_is_used(name):
    url = Avatars().build(name=name, mask="hexagon")
    assert url.startswith("https://wsrv.nl/?url=")


def test_custom_proxy_without_a_scheme_defaults_to_https(name):
    url = Avatars().build(name=name, mask="hexagon", proxy="images.example.com")
    assert url.startswith("https://images.example.com/?url=")


def test_custom_proxy_keeps_an_explicit_scheme(name):
    url = Avatars().build(name=name, mask="hexagon", proxy="https://images.example.com")
    assert url.startswith("https://images.example.com/?url=")


def test_instance_proxy_is_used_when_wrapping(name):
    url = Avatars(proxy="https://images.example.com").build(name=name, mask="hexagon")
    assert url.startswith("https://images.example.com/?url=")


def test_unknown_proxy_raises(name):
    with raises(ValueError, match="unknown proxy"):
        Avatars().build(name=name, mask="hexagon", proxy="notaproxy")


def test_unknown_proxy_raises_even_when_not_wrapping(name):
    with raises(ValueError, match="unknown proxy"):
        Avatars().build(name=name, proxy="notaproxy")


def test_default_source_is_gravatar():
    assert Avatars().source == "gravatar"


def test_source_selects_the_photo_host(name, email):
    url = Avatars().build(name=name, email=email, source="libravatar")
    assert url.startswith("https://seccdn.libravatar.org/avatar/")


def test_default_hash_is_sha256():
    assert Avatars().hash == "sha256"


def test_instance_hash_is_used_for_photo_lookups(name, email):
    digest = hashlib.md5(email.encode(), usedforsecurity=False).hexdigest()
    assert f"/avatar/{digest}?" in Avatars(hash="md5").build(name=name, email=email)


def test_configure_sets_a_persistent_hash(name, email):
    digest = hashlib.md5(email.encode(), usedforsecurity=False).hexdigest()
    url = Avatars().configure(hash="md5").build(name=name, email=email)
    assert f"/avatar/{digest}?" in url


def test_hash_applies_to_proxied_photo_lookups(name, email):
    digest = hashlib.sha256(email.encode()).hexdigest()
    url = unquote(Avatars().build(name=name, email=email, mask="hexagon"))
    assert f"/avatar/{digest}?s=128&d=404" in url


def test_masks_without_an_email_proxy_the_initials_directly(name):
    url = Avatars().build(name=name, mask="hexagon")
    query = parse_qs(urlsplit(url).query)
    assert query["url"] == [Avatars().build(name=name)]
    assert query["mask"] == ["hexagon"]
    assert "default" not in query
    assert "gravatar" not in url


def test_whole_float_options_drop_the_decimal(name, email):
    assert "/2/1/0/1/1/" in Avatars().build(name=name, font_size=1.0)
    assert "rgba(" not in Avatars().build(name=name, alpha=1.0)
    assert ",1)" in unquote(Avatars().build(name=name, email=email, alpha=1.0))


def test_unknown_hash_raises(name, email):
    with raises(ValueError, match="unknown hash: 'sha1'"):
        Avatars().build(name=name, email=email, hash="sha1")


def test_unknown_source_raises(name, email):
    with raises(ValueError, match="unknown source"):
        Avatars().build(name=name, email=email, source="notarealsource")


def test_unknown_source_raises_even_without_email(name):
    with raises(ValueError, match="unknown source"):
        Avatars().build(name=name, source="notarealsource")


def test_custom_source_without_a_scheme_defaults_to_https(name, email):
    url = Avatars().build(
        name=name,
        email=email,
        source="avatars.example.com",
    )
    assert url.startswith("https://avatars.example.com/avatar/")


def test_custom_source_keeps_an_explicit_scheme(name, email):
    url = Avatars().build(
        name=name,
        email=email,
        source="https://avatars.example.com",
    )
    assert url.startswith("https://avatars.example.com/avatar/")


def test_configure_updates_host_in_place():
    avatars = Avatars()
    avatars.configure(host="https://avatars.example.com")
    assert avatars.host == "https://avatars.example.com"


def test_configure_updates_proxy_in_place():
    avatars = Avatars()
    avatars.configure(proxy="https://images.example.com")
    assert avatars.proxy == "https://images.example.com"


def test_configure_updates_region_in_place():
    avatars = Avatars()
    avatars.configure(region="eu")
    assert avatars.region == "eu"


def test_configure_updates_source_in_place():
    avatars = Avatars()
    avatars.configure(source="libravatar")
    assert avatars.source == "libravatar"


def test_host_can_be_overridden_per_call_without_mutating_the_instance(name):
    avatars = Avatars(region="eu")
    url = avatars.build(name=name, host="https://avatars.example.com")
    assert url.startswith("https://avatars.example.com/api/")
    assert avatars.host is None
    assert avatars.region == "eu"


def test_proxy_can_be_overridden_per_call_without_mutating_the_instance(name):
    avatars = Avatars()
    url = avatars.build(name=name, mask="hexagon", proxy="https://images.example.com")
    assert url.startswith("https://images.example.com/?url=")
    assert avatars.proxy is None


def test_region_can_be_overridden_per_call_without_mutating_the_instance(name):
    avatars = Avatars(region="eu")
    url = avatars.build(name=name, region="na")
    assert url.startswith("https://na.ui-avatars.com/api/")
    assert avatars.region == "eu"


def test_source_can_be_overridden_per_call_without_mutating_the_instance(name, email):
    avatars = Avatars()
    url = avatars.build(name=name, email=email, source="libravatar")
    assert url.startswith("https://seccdn.libravatar.org/avatar/")
    assert avatars.source == "gravatar"


def test_default_format_is_none():
    assert Avatars().format is None


def test_email_with_gravatar_defaults_to_png(name, email):
    url = Avatars().build(name=name, email=email)
    assert url.endswith("%2Fpng")


def test_email_with_libravatar_defaults_to_svg(name, email):
    url = Avatars().build(name=name, email=email, source="libravatar")
    assert url.endswith("%2Fsvg")


def test_email_with_rounded_defaults_to_png_even_on_libravatar(name, email):
    url = Avatars().build(name=name, email=email, rounded=True, source="libravatar")
    assert url.startswith("https://wsrv.nl/?url=")
    assert url.endswith("&output=png")
    assert "rgba" in url


def test_no_email_defaults_to_svg_regardless_of_source(name):
    url = Avatars().build(name=name, source="libravatar")
    assert url.endswith("/svg")


def test_format_can_force_svg_on_gravatar_even_though_it_is_broken_there(name, email):
    url = Avatars().build(name=name, email=email, format="svg")
    assert url.endswith("%2Fsvg")


def test_format_can_force_png_on_libravatar(name, email):
    url = Avatars().build(name=name, email=email, source="libravatar", format="png")
    assert url.endswith("%2Fpng")


def test_format_can_force_png_without_an_email(name):
    url = Avatars().build(name=name, format="png")
    assert url.endswith("/png")
    assert "wsrv.nl" not in url


def test_non_standard_format_is_proxied_through_wsrv(name):
    url = Avatars().build(name=name, format="webp")
    assert url.startswith("https://wsrv.nl/?url=")
    assert url.endswith("&output=webp")
    assert "ui-avatars.com" in unquote(url)


def test_non_standard_format_with_email_is_proxied_through_wsrv(name, email):
    url = Avatars().build(name=name, email=email, format="webp")
    assert url.startswith("https://wsrv.nl/?url=")
    assert url.endswith("&output=webp")
    assert "gravatar.com" in unquote(url)


def test_configure_updates_format_in_place():
    avatars = Avatars()
    avatars.configure(format="png")
    assert avatars.format == "png"


def test_format_can_be_overridden_per_call_without_mutating_the_instance(name):
    avatars = Avatars(format="png")
    url = avatars.build(name=name, format="svg")
    assert url.endswith("/svg")
    assert avatars.format == "png"


def test_default_ui_avatars_options_match_the_original_hardcoded_values(name):
    avatars = Avatars()
    assert avatars.length == 2
    assert avatars.font_size == 0.4
    assert avatars.rounded is False
    assert avatars.bold is True
    assert avatars.uppercase is True
    assert avatars.build(name=name).endswith("/2/0.4/0/1/1/svg")


def test_custom_ui_avatars_options_appear_in_the_url(name):
    avatars = Avatars(
        bold=False,
        font_size=0.5,
        length=1,
        rounded=True,
        uppercase=False,
    )
    assert avatars.build(name=name).endswith("/1/0.5/1/0/0/svg")


def test_default_mask_is_none():
    assert Avatars().mask is None


def test_rounded_without_email_is_not_proxied_through_wsrv(name):
    url = Avatars().build(name=name, rounded=True)
    assert url.startswith("https://ui-avatars.com/api/")
    assert "wsrv.nl" not in url
    assert url.endswith("/2/0.4/1/1/1/svg")


def test_email_without_rounded_or_mask_is_not_proxied_through_wsrv(name, email):
    url = Avatars().build(name=name, email=email)
    assert url.startswith("https://www.gravatar.com/avatar/")
    assert "wsrv.nl" not in url


def test_email_with_rounded_is_proxied_through_wsrv(name, email):
    url = Avatars().build(name=name, email=email, rounded=True)
    assert url.startswith("https://wsrv.nl/?url=")
    assert "&w=128&h=128" in url
    assert "&mask=circle" in url
    assert url.endswith("&output=png")
    assert "gravatar.com" in unquote(url)


def test_wsrv_uses_404_and_its_own_default_for_email_fallback(name, email):
    url = Avatars().build(name=name, email=email, rounded=True)
    query = parse_qs(urlsplit(url).query)
    source_query = parse_qs(urlsplit(query["url"][0]).query)

    assert source_query == {"s": ["128"], "d": ["404"]}
    assert query["default"][0].startswith("https://ui-avatars.com/api/")


def test_circle_mask_makes_the_email_fallback_rounded(name, email):
    url = Avatars().build(name=name, email=email, mask="circle")
    default = parse_qs(urlsplit(url).query)["default"][0]

    assert default.startswith("https://ui-avatars.com/api/")
    assert "/2/0.4/1/1/1/png" in default


def test_wsrv_wraps_a_masked_email_fallback(name, email):
    url = Avatars().build(name=name, email=email, mask="hexagon")
    outer_query = parse_qs(urlsplit(url).query)
    default = outer_query["default"][0]
    default_query = parse_qs(urlsplit(default).query)

    assert default.startswith("https://wsrv.nl/?url=")
    assert default_query["url"][0].startswith("https://ui-avatars.com/api/")
    assert default_query["mask"] == ["hexagon"]


def test_mask_is_proxied_through_wsrv_even_without_email(name):
    url = Avatars().build(name=name, mask="hexagon")
    assert url.startswith("https://wsrv.nl/?url=")
    assert "&mask=hexagon" in url
    assert url.endswith("&output=png")
    assert "ui-avatars.com" in unquote(url)


def test_mask_with_email_is_proxied_through_wsrv(name, email):
    url = Avatars().build(name=name, email=email, mask="hexagon")
    assert url.startswith("https://wsrv.nl/?url=")
    assert "&mask=hexagon" in url
    assert url.endswith("&output=png")
    assert "gravatar.com" in unquote(url)


def test_custom_mask_is_passed_through_to_wsrv(name):
    url = Avatars().build(name=name, mask="hexagon")
    assert url.startswith("https://wsrv.nl/?url=")
    assert "&mask=hexagon" in url


def test_explicit_mask_overrides_the_rounded_circle_default(name, email):
    url = Avatars().build(name=name, email=email, rounded=True, mask="hexagon")
    assert "&mask=hexagon" in url
    assert "&mask=circle" not in url


def test_wsrv_proxy_uses_the_requested_size(name, email):
    url = Avatars(size=256).build(name=name, email=email, rounded=True)
    assert "&w=256&h=256" in url
    assert "s=256" in unquote(url)


def test_wsrv_proxy_uses_the_requested_format(name, email):
    url = Avatars().build(name=name, email=email, rounded=True, format="jpg")
    assert url.endswith("&output=jpg")


def test_rounded_email_proxy_works_with_libravatar(name, email):
    url = Avatars().build(name=name, email=email, rounded=True, source="libravatar")
    assert url.startswith("https://wsrv.nl/?url=")
    assert "libravatar.org" in unquote(url)
    assert "&mask=circle" in url
    assert url.endswith("&output=png")


def test_instance_mask_wraps_through_wsrv(name):
    url = Avatars(mask="hexagon").build(name=name)
    assert url.startswith("https://wsrv.nl/?url=")
    assert "&mask=hexagon" in url


def test_instance_rounded_wraps_email_urls_through_wsrv(name, email):
    url = Avatars(rounded=True).build(name=name, email=email)
    assert url.startswith("https://wsrv.nl/?url=")
    assert "&mask=circle" in url


def test_configure_mask_enables_the_proxy(name):
    avatars = Avatars().configure(mask="hexagon")
    url = avatars.build(name=name)
    assert url.startswith("https://wsrv.nl/?url=")
    assert "&mask=hexagon" in url


def test_configure_rounded_enables_the_email_proxy(name, email):
    avatars = Avatars().configure(rounded=True)
    url = avatars.build(name=name, email=email)
    assert url.startswith("https://wsrv.nl/?url=")
    assert "&mask=circle" in url


def test_configure_updates_mask_in_place():
    avatars = Avatars()
    avatars.configure(mask="hexagon")
    assert avatars.mask == "hexagon"


def test_mask_can_be_overridden_per_call_without_mutating_the_instance(name):
    avatars = Avatars()
    url = avatars.build(name=name, mask="hexagon")
    assert url.startswith("https://wsrv.nl/?url=")
    assert avatars.mask is None


def test_rounded_can_be_disabled_per_call_without_mutating_the_instance(name, email):
    avatars = Avatars(rounded=True)
    url = avatars.build(name=name, email=email, rounded=False)
    assert url.startswith("https://www.gravatar.com/avatar/")
    assert "wsrv.nl" not in url
    assert avatars.rounded is True


def test_default_alpha_is_0_2():
    assert Avatars().alpha == 0.2


def test_default_alpha_matches_between_svg_and_rgba_paths(name, email):
    avatars = Avatars(colors=["#000000"])
    svg_url = avatars.build(name=name)
    png_url = unquote(avatars.build(name=name, email=email))
    assert "/00000033/" in svg_url
    assert "rgba(0,0,0,0.2)" in png_url


def test_custom_alpha_changes_both_representations(name, email):
    avatars = Avatars(colors=["#000000"], alpha=0.5)
    svg_url = avatars.build(name=name)
    png_url = unquote(avatars.build(name=name, email=email))
    # 0.5 * 255 = 127.5, rounds to 128 = 0x80
    assert "/00000080/" in svg_url
    assert "rgba(0,0,0,0.5)" in png_url


def test_alpha_is_clamped_to_a_valid_hex_byte_range(name):
    avatars = Avatars(colors=["#000000"], alpha=2)
    url = avatars.build(name=name)
    assert "/000000/" in url


def test_configure_updates_colors_in_place(name):
    avatars = Avatars(colors=["000000"])
    avatars.configure(colors=["ffffff"])
    assert "/ffffff/" in avatars.build(name=name)


def test_configure_can_switch_to_tuple_color_entries(name):
    avatars = Avatars()
    avatars.configure(colors=[("#fee2e2", "#ef4444")])
    assert "/fee2e233/ef4444/" in avatars.build(name=name)


def test_configure_updates_size_in_place():
    avatars = Avatars()
    avatars.configure(size=64)
    assert avatars.size == 64


def test_configure_updates_ui_avatars_options_in_place(name):
    avatars = Avatars()
    avatars.configure(
        bold=False,
        font_size=0.5,
        length=1,
        rounded=True,
        uppercase=False,
    )
    assert avatars.build(name=name).endswith("/1/0.5/1/0/0/svg")


def test_configure_leaves_ui_avatars_options_unchanged_when_omitted(name):
    avatars = Avatars(rounded=True)
    avatars.configure(size=256)
    assert avatars.rounded is True
    assert avatars.build(name=name).endswith("/2/0.4/1/1/1/svg")


def test_configure_updates_alpha_in_place():
    avatars = Avatars()
    avatars.configure(alpha=0.5)
    assert avatars.alpha == 0.5


def test_configure_leaves_omitted_fields_unchanged():
    avatars = Avatars(colors=["000000"], size=64)
    avatars.configure(size=256)
    assert avatars.colors == ["000000"]
    assert avatars.size == 256


def test_configure_returns_self_for_chaining():
    avatars = Avatars()
    assert avatars.configure(size=64) is avatars


def test_configure_copies_the_given_colors_list():
    avatars = Avatars()
    colors = ["000000"]
    avatars.configure(colors=colors)
    colors.append("ffffff")
    assert avatars.colors == ["000000"]


def test_build_accepts_per_call_overrides_without_mutating_the_instance(name):
    avatars = Avatars()
    url = avatars.build(name=name, size=64, rounded=True)
    assert "/64/" in url
    assert avatars.size == 128
    assert avatars.rounded is False


def test_build_falls_back_to_instance_configuration_when_no_override_given(name):
    avatars = Avatars(size=256, bold=False)
    assert avatars.build(name=name) == avatars.build(name=name, size=None, bold=None)


def test_alpha_can_be_overridden_per_call_without_mutating_the_instance(name):
    avatars = Avatars(colors=["#000000"])
    url = avatars.build(name=name, alpha=0.5)
    assert "/00000080/" in url
    assert avatars.alpha == 0.2


def test_color_bypasses_the_configured_palette(name):
    avatars = Avatars(colors=["#000000"])
    url = avatars.build(name=name, color="#dc2626")
    assert "/dc2626/" in url


def test_color_combines_with_font_color(name):
    avatars = Avatars()
    url = avatars.build(name=name, color="#fee2e2", font_color="#dc2626")
    assert "/fee2e233/dc2626/" in url


def test_color_does_not_mutate_the_instance(name):
    avatars = Avatars()
    avatars.build(name=name, color="#dc2626")
    assert avatars.colors == Avatars.COLORS


def test_random_color_uses_auto_text_color(name):
    url = Avatars().build(name=name, color="random")
    assert "/random/auto/" in url


def test_random_background_uses_auto_text_color(name):
    url = Avatars().build(name=name, background="random")
    assert "/random/auto/" in url


def test_random_color_works_on_the_png_path(name, email):
    url = unquote(Avatars().build(name=name, email=email, color="random"))
    assert "/random/auto/" in url


def test_random_background_works_on_the_png_path(name, email):
    url = unquote(Avatars().build(name=name, email=email, background="random"))
    assert "/random/auto/" in url


def test_shared_avatars_instance_is_the_same_object_across_imports():
    from ui_avatars.generator import avatars as avatars_from_generator

    assert avatars is avatars_from_generator


def test_shared_avatars_instance_has_default_configuration():
    assert isinstance(avatars, Avatars)
    assert avatars.colors == Avatars.COLORS
    assert avatars.host is None
    assert avatars.proxy is None
    assert avatars.region is None
    assert avatars.size == 128
    assert avatars.rounded is False
    assert avatars.mask is None
    assert avatars.source == Avatars.GRAVATAR
    assert avatars.format is None
    assert avatars.alpha == 0.2


def test_image_is_proxied_through_wsrv_with_fit_cover_and_size(name):
    avatars = Avatars()
    url = avatars.build(name=name, image="https://example.com/avatar.jpg")
    assert url.startswith("https://wsrv.nl/?url=")
    assert "https%3A%2F%2Fexample.com%2Favatar.jpg" in url
    assert "&w=128&h=128" in url
    assert "&fit=cover" in url
    assert "default=https%3A%2F%2Fui-avatars.com%2Fapi%2F" in url


def test_image_prefers_over_email_with_initials_fallback(name, email):
    avatars = Avatars()
    url = avatars.build(name=name, email=email, image="https://example.com/pic.png")
    assert url.startswith("https://wsrv.nl/?url=")
    assert "https%3A%2F%2Fexample.com%2Fpic.png" in url
    assert "gravatar.com" not in url
    assert "default=https%3A%2F%2Fui-avatars.com%2Fapi%2F" in url


def test_image_supports_rounded(name):
    avatars = Avatars()
    url = avatars.build(name=name, image="https://example.com/pic.png", rounded=True)
    assert url.startswith("https://wsrv.nl/?url=")
    assert "&mask=circle" in url


def test_image_supports_mask(name):
    avatars = Avatars()
    url = avatars.build(name=name, image="https://example.com/pic.png", mask="hexagon")
    assert url.startswith("https://wsrv.nl/?url=")
    assert "&mask=hexagon" in url


def test_image_supports_custom_size(name):
    avatars = Avatars()
    url = avatars.build(name=name, image="https://example.com/pic.png", size=256)
    assert "&w=256&h=256" in url


def test_image_supports_custom_format(name):
    avatars = Avatars()
    url = avatars.build(name=name, image="https://example.com/pic.png", format="webp")
    assert url.endswith("&output=webp")


def test_none_image_falls_back_to_initials(name):
    avatars = Avatars()
    url = avatars.build(name=name, image=None)
    assert url.startswith("https://ui-avatars.com/api/")


def test_none_image_falls_back_to_email_gravatar(name, email):
    avatars = Avatars()
    url = avatars.build(name=name, email=email, image=None)
    assert url.startswith("https://www.gravatar.com/avatar/")


def test_image_empty_without_name_or_email_raises():
    avatars = Avatars()
    with raises(ValueError, match="requires at least one"):
        avatars.build(image="")


def test_image_with_url_attribute_is_supported(name):
    class FileFieldObject:
        url = "https://cdn.example.com/user.png"

    avatars = Avatars()
    url = avatars.build(name=name, image=FileFieldObject())
    assert "https%3A%2F%2Fcdn.example.com%2Fuser.png" in url


def test_image_with_none_url_attribute_falls_back(name):
    class NoneUrlObject:
        url = None

    avatars = Avatars()
    url = avatars.build(name=name, image=NoneUrlObject())
    assert url.startswith("https://ui-avatars.com/api/")


def test_image_django_field_file_emulation_with_file(name):
    class MockDjangoFieldFile:
        def __init__(self, path):
            self.name = path

        def __bool__(self):
            return bool(self.name)

        @property
        def url(self):
            if not self.name:
                raise ValueError(
                    "The 'avatar' attribute has no file associated with it."
                )
            return f"/media/{self.name}"

    avatars = Avatars()
    field = MockDjangoFieldFile("avatars/ada.png")
    assert avatars.build(name=name, image=field) == "/media/avatars/ada.png"


def test_image_django_field_file_emulation_without_file(name):
    class MockDjangoFieldFile:
        def __init__(self, path):
            self.name = path

        def __bool__(self):
            return bool(self.name)

        @property
        def url(self):
            if not self.name:
                raise ValueError(
                    "The 'avatar' attribute has no file associated with it."
                )
            return f"/media/{self.name}"

    avatars = Avatars()
    empty_field = MockDjangoFieldFile(None)
    url = avatars.build(name=name, image=empty_field)
    assert url.startswith("https://ui-avatars.com/api/")
    assert "wsrv.nl" not in url


def test_image_with_nested_file_url_is_supported(name):
    class FieldFile:
        url = "https://cdn.example.com/featured.png"

    class RelatedImage:
        file = FieldFile()

    avatars = Avatars()
    url = avatars.build(name=name, image=RelatedImage())
    assert "https%3A%2F%2Fcdn.example.com%2Ffeatured.png" in url


def test_image_prefers_url_over_nested_file_url(name):
    class RelatedImage:
        url = "https://cdn.example.com/preferred.png"
        file = type("File", (), {"url": "https://cdn.example.com/nested.png"})()

    avatars = Avatars()
    url = avatars.build(name=name, image=RelatedImage())
    assert "https%3A%2F%2Fcdn.example.com%2Fpreferred.png" in url
    assert "nested.png" not in url


def test_image_with_empty_nested_file_falls_back(name):
    class EmptyFieldFile:
        url = None

        def __bool__(self):
            return False

    class RelatedImage:
        file = EmptyFieldFile()

    avatars = Avatars()
    url = avatars.build(name=name, image=RelatedImage())
    assert url.startswith("https://ui-avatars.com/api/")
    assert "wsrv.nl" not in url


def test_image_without_url_or_file_falls_back(name):
    avatars = Avatars()
    url = avatars.build(name=name, image=object())
    assert url.startswith("https://ui-avatars.com/api/")
    assert "wsrv.nl" not in url


def test_default_base_is_none():
    assert Avatars().base is None


def test_instance_base_resolves_relative_image_url(name):
    avatars = Avatars(base="https://example.com")
    url = avatars.build(name=name, image="/media/avatar.jpg")
    assert "https%3A%2F%2Fexample.com%2Fmedia%2Favatar.jpg" in url


def test_instance_base_resolves_relative_django_field_file_url(name):
    class MockDjangoFieldFile:
        url = "/media/avatars/ada.png"

    avatars = Avatars(base="https://example.com")
    url = avatars.build(name=name, image=MockDjangoFieldFile())
    assert "https%3A%2F%2Fexample.com%2Fmedia%2Favatars%2Fada.png" in url


def test_instance_base_does_not_change_absolute_image_url(name):
    avatars = Avatars(base="https://example.com")
    url = avatars.build(name=name, image="https://cdn.example.com/avatar.jpg")
    query = parse_qs(urlsplit(url).query)
    assert query["url"][0] == "https://cdn.example.com/avatar.jpg"


def test_base_can_be_overridden_per_call_without_mutating_the_instance(name):
    avatars = Avatars(base="https://example.com")
    url = avatars.build(
        name=name,
        image="/media/avatar.jpg",
        base="https://cdn.example.com",
    )
    assert "https%3A%2F%2Fcdn.example.com%2Fmedia%2Favatar.jpg" in url
    assert avatars.base == "https://example.com"


def test_build_without_base_serves_relative_image_url_unchanged(name, email):
    url = Avatars().build(
        name=name, email=email, image="/media/avatar.jpg", mask="hexagon"
    )
    assert url == "/media/avatar.jpg"


@mark.parametrize(
    "image",
    [
        "media/avatar.jpg",
        "//cdn.example.com/avatar.jpg",
        "http://localhost:8000/avatar.jpg",
        "http://app.localhost/avatar.jpg",
        "https://myapp.test/avatar.jpg",
        "http://box.local/avatar.jpg",
        "http://myapp.internal/avatar.jpg",
        "http://nas.lan/avatar.jpg",
        "http://router.home.arpa/avatar.jpg",
        "https://foo.example/avatar.jpg",
        "http://myapp:8000/avatar.jpg",
        "http://LOCALHOST./avatar.jpg",
        "http://user:pass@localhost/avatar.jpg",
        "http://0.0.0.0:8000/avatar.jpg",
        "http://127.0.0.1/avatar.jpg",
        "http://10.0.0.5/avatar.jpg",
        "http://169.254.1.1/avatar.jpg",
        "http://172.16.0.1/avatar.jpg",
        "http://172.31.255.255/avatar.jpg",
        "http://192.168.1.2:8080/avatar.jpg",
        "http://[::1]:8000/avatar.jpg",
        "http://[fd00::1]/avatar.jpg",
        "http://[fe80::1]/avatar.jpg",
    ],
)
def test_local_images_are_served_unchanged(name, image):
    assert Avatars().build(name=name, image=image, rounded=True) == image


@mark.parametrize(
    "image",
    [
        "https://example.com/avatar.jpg",
        "https://cdn.example.com/avatar.jpg?size=2",
        "http://172.32.0.1/avatar.jpg",
        "http://8.8.8.8/avatar.jpg",
        "https://10.example.com/avatar.jpg",
        "https://172.16.0.1.nip.io/avatar.jpg",
        "http://[2001:db8::1]/avatar.jpg",
        "https://testing.com/avatar.jpg",
    ],
)
def test_public_images_are_proxied(name, image):
    assert Avatars().build(name=name, image=image).startswith("https://wsrv.nl/?url=")


def test_base_on_a_local_host_serves_the_image_unchanged(name):
    url = Avatars(base="http://localhost:8000").build(
        name=name, image="/media/avatar.jpg"
    )
    assert url == "http://localhost:8000/media/avatar.jpg"


def test_configure_updates_base_in_place():
    avatars = Avatars()
    avatars.configure(base="https://example.com")
    assert avatars.base == "https://example.com"


def test_configure_base_resolves_relative_image_url(name):
    avatars = Avatars().configure(base="https://example.com")
    url = avatars.build(name=name, image="/media/avatar.jpg")
    assert "https%3A%2F%2Fexample.com%2Fmedia%2Favatar.jpg" in url
