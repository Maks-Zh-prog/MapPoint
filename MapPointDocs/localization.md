# Localization

The display order comes from LANGUAGES. English is the default. Only an explicit selection is saved under preferredLanguage. Russian source messages are the fallback. The UTF-8 catalogs in MapPoint/MapPointLocales (desktop) and MapPointCore/MapPointLocales (library) map each Russian message to a translation. Keep every {} placeholder in the same order. Keep leading or trailing spaces and Markdown formatting where relevant.

1. Copy en.json under a new language code. Translate its values and leave the keys unchanged.
2. Register the language in LANGUAGES in MapPointCore/i18n.py. Use a short label in the target language.
3. Add MapPointDocs/quick.CODE.md, MapPointDocs/guide.CODE.md and MapPointDocs/license.CODE.md in UTF-8. Link all three from README.md and update the optional printable guide separately.
4. Extend MapPointTests/test_v24.py and check the new language in each selection mode. Include tooltips, help, HTML export and a restart.

Widget labels are bound once in MapPoint/MapPointUI/languages.py. For dynamic text use tr(source, *values). Never translate mode IDs, user-entered names or exported data keys. Native file dialogs can follow the system language.
