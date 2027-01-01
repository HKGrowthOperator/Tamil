"""Kaputte und bösartige Angaben in öffentlichen Adressen: nie Fehler 500, nie ungefiltert in der Seite."""

import pytest

BOESE = ["%ff%fe", "%22%3E%3Cscript%3Ealert(1)%3C/script%3E", "a" * 2000, "99999999999999999999", "%0d%0aSet-Cookie:qx=1"]


@pytest.mark.parametrize(
    "adresse",
    ["/?s=%s", "/?s[]=%s", "/%s-konzert-berlin/", "/stadt/%s/", "/termine.ics?stadt=%s", "/termine.ics?stadt[]=%s", "/verzeichnis/?q=%s", "/verzeichnis/?q[]=%s",
     "/werben/?platz[]=%s", "/kontakt/?art[]=%s", "/?p=1&preview=true&entwurf[]=%s", "/wp-json/tamil-site/v1/suche?q[]=%s"],
)
def test_unsinn_in_der_adresse(wp, adresse):
    for b in BOESE:
        r = wp.get(adresse.replace("%s", b), allow_redirects=False)
        assert r.status_code < 500 and "<script>alert(1)" not in r.text and "qx=" not in r.headers.get("Set-Cookie", ""), b[:30]
        assert "Warning</b>" not in r.text and "Fatal error" not in r.text, b[:30]
