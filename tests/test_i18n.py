"""Comprueba que las traducciones de todos los idiomas son coherentes."""

import unittest

from src.i18n import _STRINGS, DEFAULT_LANG


class TranslationsTest(unittest.TestCase):
    """Compara cada idioma con el idioma por defecto."""

    def test_same_keys(self) -> None:
        reference = set(_STRINGS[DEFAULT_LANG])
        for lang, texts in _STRINGS.items():
            with self.subTest(lang=lang):
                # La diferencia simétrica muestra las claves que sobran o faltan
                self.assertEqual(set(texts) ^ reference, set())

    def test_same_placeholders(self) -> None:
        for lang, texts in _STRINGS.items():
            for key, reference in _STRINGS[DEFAULT_LANG].items():
                with self.subTest(lang=lang, key=key):
                    self.assertEqual(
                        texts.get(key, "").count("{}"), reference.count("{}")
                    )


if __name__ == "__main__":
    unittest.main()