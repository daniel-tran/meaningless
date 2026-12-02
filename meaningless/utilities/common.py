from urllib.request import urlopen
from urllib.error import URLError
from time import sleep
import re
import unicodedata

# translation_data is imported both as part of the package and when this file is run as a script
# for its doctests (python meaningless/utilities/common.py), which does not set __package__.
if __package__:
    from meaningless.utilities.translation_data import (
        ENGLISH_CHAPTER_OVERRIDES,
        EXTRA_BOOKS,
        GREEK_ALIASES,
        GREEK_BOOKS,
        HHH_ALIASES,
        HHH_BOOKS,
        OJB_ALIASES,
        OJB_BOOKS,
        THGNT_ALIASES,
        THGNT_BOOKS,
        WLC_ALIASES,
        WLC_BOOKS,
        copyright_url,
    )
    from meaningless.utilities.language_catalogues import (
        BOOK_LISTS,
        ENGLISH_BOOK_NAMES,
        OTHER_LANGUAGE_EDITIONS,
    )
else:  # pragma: no cover
    from translation_data import (
        ENGLISH_CHAPTER_OVERRIDES,
        EXTRA_BOOKS,
        GREEK_ALIASES,
        GREEK_BOOKS,
        HHH_ALIASES,
        HHH_BOOKS,
        OJB_ALIASES,
        OJB_BOOKS,
        THGNT_ALIASES,
        THGNT_BOOKS,
        WLC_ALIASES,
        WLC_BOOKS,
        copyright_url,
    )
    from language_catalogues import (
        BOOK_LISTS,
        ENGLISH_BOOK_NAMES,
        OTHER_LANGUAGE_EDITIONS,
    )

# This is a collection of helper methods used across the various modules.

MEANINGLESS_VERSION = '1.5.0'
'''
The current version of the Meaningless library.
'''


def is_unsupported_translation(translation):
    """
    A helper function to determine if the provided translation code is supported

    :param translation: Translation code
    :type translation: str
    :return: True = the translation is not supported, False = the translation is supported
    :rtype: bool

    >>> is_unsupported_translation('msg')
    True
    >>> is_unsupported_translation('NIV')
    False
    """
    # MSG and PHILLIPS number verses in ranges (for example "2-11"), which cannot be stored as one
    # passage per verse. CJB and NMB were removed after Bible Gateway numbering regressions.
    return translation.upper() not in BIBLE_TRANSLATIONS.keys()


def is_matching_translation(translation1, translation2):
    """
    A helper function to compare two translation strings and determine if they are equivalent.
    This will also consider any applicable translation aliases.

    :param translation1: First translation code
    :type translation1: str
    :param translation2: Second translation code
    :type translation2: str
    :return: True = both translations are equivalent, False = the translations are different
    :rtype: bool

    >>> is_matching_translation('NIV', 'NIV')
    True
    >>> is_matching_translation('NlT', 'nLt')
    True
    >>> is_matching_translation('NLT', 'NIV')
    False
    >>> is_matching_translation('NIV ', 'NIV')
    False
    >>> is_matching_translation('NRSV', 'NRSVUE')
    True

    """
    translation_first = translation1.upper()
    translation_second = translation2.upper()
    aliases_nrsv = ['NRSV', 'NRSVUE']
    return translation_first == translation_second or \
        (translation_first in aliases_nrsv and translation_second in aliases_nrsv)


def get_end_of_chapter():
    """
    A helper function to define the max. number of passages any chapter could possibly have.
    This is based on functionality present on Bible Gateway where a very large number is capped to the chapter's end.

    :return: A static number
    :rtype: int
    """
    return 9000


# Case-folded alternate spellings that are not tied to one translation. The value is also case-folded
# and is looked up again, so it can name either a canonical book or another alias.
_GLOBAL_BOOK_ALIASES = {
    'song of solomon': 'song of songs',
    'psalms': 'psalm',
    'phillippians': 'philippians',
}


def _fold_book_name(book):
    """Normalise a book name for comparison without changing the form sent to Bible Gateway."""
    return unicodedata.normalize('NFC', str(book)).casefold()


def resolve_book(book, translation='NIV'):
    """
    Resolve a book name to the form Bible Gateway uses for that translation, and its chapter count.

    Matching ignores case and Unicode composition. English names are accepted for Hebrew, Greek and
    the Orthodox Jewish Bible via each translation's alias table. ``Song of Solomon``, ``Psalms`` and
    the one-L spelling of Philippians are accepted for every translation that uses the usual name.

    :param book: Name of the book
    :type book: str
    :param translation: Translation code. For example, 'NIV', 'WLC', 'SBLGNT'
    :type translation: str
    :return: Canonical book name and chapter count. The name is None when the book is not in the
             translation, including when the translation is unsupported or the testament is absent.
    :rtype: tuple[str or None, int]
    """
    bible_translation = translation.upper()
    if bible_translation not in BIBLE_TRANSLATIONS:
        return None, 0
    entry = BIBLE_TRANSLATIONS[bible_translation]
    books = entry['Books']
    folded_books = {_fold_book_name(name): name for name in books}
    folded_aliases = {_fold_book_name(alias): canonical
                      for alias, canonical in entry.get('Aliases', {}).items()}

    def lookup(folded_name):
        if folded_name in folded_books:
            canonical = folded_books[folded_name]
            return canonical, books[canonical]
        canonical = folded_aliases.get(folded_name)
        if canonical is not None and _fold_book_name(canonical) in folded_books:
            canonical = folded_books[_fold_book_name(canonical)]
            return canonical, books[canonical]
        redirected = _GLOBAL_BOOK_ALIASES.get(folded_name)
        if redirected and redirected != folded_name:
            return lookup(redirected)
        return None, 0

    return lookup(_fold_book_name(book))


def get_chapter_count(book, translation='NIV'):
    """
    A helper function to return the number of chapters in a given book for a particular translation.

    :param book: Name of the book
    :type book: str
    :param translation: Translation code for the particular book. For example, 'NIV', 'ESV', 'NLT'
    :type translation: str
    :return: Number of chapters in the book. 0 usually means an invalid book or unsupported translation.
    :rtype: int

    >>> get_chapter_count('Ecclesiastes')
    12
    >>> get_chapter_count('Barnabas')
    0
    >>> get_chapter_count('Ecclesiastes', translation='msg')
    0
    >>> get_chapter_count('Juan', 'RVA')
    21
    >>> get_chapter_count('Song Of Solomon')
    8
    >>> get_chapter_count('Psalms')
    150
    >>> get_chapter_count('Joel', 'WLC')
    4
    >>> get_chapter_count('יואל', 'WLC')
    4
    >>> get_chapter_count('John', 'SBLGNT')
    21
    >>> get_chapter_count('ΚΑΤΑ ΙΩΑΝΝΗΝ', 'SBLGNT')
    21
    >>> get_chapter_count('Genesis', 'SBLGNT')
    0
    >>> get_chapter_count('Revelation', 'DLNT')
    22
    >>> get_chapter_count('Daniel', 'DRA')
    14
    >>> get_chapter_count('Tobit', 'CEB')
    14
    >>> get_chapter_count('John', 'RVA')
    21
    >>> get_chapter_count('Juan', 'RVR1960')
    21
    >>> get_chapter_count('Tobit', 'BOB')
    14
    >>> get_chapter_count('Genesis', 'AMU')
    0
    >>> get_chapter_count('Psalm', 'NGU-DE')
    150
    """
    _canonical, count = resolve_book(book, translation)
    return count


def get_gateway_book_name(book, translation='NIV'):
    """
    Return the book name that Bible Gateway accepts for this translation.

    Title-cased Greek is not accepted by the site, so the stored catalogue keeps the published
    spelling (often uppercase Greek, or the Hebrew name) and this function returns that spelling.

    :param book: Name of the book, in English or in the translation's own language
    :type book: str
    :param translation: Translation code
    :type translation: str
    :return: Book name to use in a Bible Gateway search. The input is returned, Unicode-normalised,
             when it is not a known book.
    :rtype: str

    >>> get_gateway_book_name('John', 'SBLGNT')
    'ΚΑΤΑ ΙΩΑΝΝΗΝ'
    >>> get_gateway_book_name('κατα ιωαννην', 'SBLGNT')
    'ΚΑΤΑ ΙΩΑΝΝΗΝ'
    >>> get_gateway_book_name('ecclesiastes')
    'Ecclesiastes'
    >>> get_gateway_book_name('Barnabas')
    'Barnabas'
    """
    canonical, _count = resolve_book(book, translation)
    if canonical:
        return canonical
    return unicodedata.normalize('NFC', str(book))


def _read_superscript_digits(text, index):
    """Read a run of superscript digits starting at index. Returns ``(number, new_index)`` or None."""
    superscript_digits = '⁰¹²³⁴⁵⁶⁷⁸⁹'
    end = index
    while end < len(text) and text[end] in superscript_digits:
        end += 1
    if end == index:
        return None
    number = int(text[index:end].translate(str.maketrans(superscript_digits, '0123456789')))
    return number, end


def leading_superscript_number(text):
    """
    Read a single verse number from leading superscript digits.

    A range such as ``²-¹¹`` is not a single verse and returns None. Whitespace before the digits
    is ignored.

    :param text: Passage text
    :type text: str
    :return: The verse number, or None when the text does not start with a single superscript verse.
    :rtype: int or None

    >>> leading_superscript_number('¹² The next verse')
    12
    >>> leading_superscript_number('  ³ In the beginning')
    3
    >>> leading_superscript_number('²-¹¹ Smoke') is None
    True
    >>> leading_superscript_number('No number here') is None
    True
    """
    span = leading_superscript_span(text)
    if span is None or span[0] != span[1]:
        return None
    return span[0]


def leading_superscript_span(text):
    """
    Read a leading superscript verse or verse range.

    ``¹-²`` covers both verses. Editions such as the Living Bible print one paragraph for the
    whole range and return that same paragraph for every verse inside it.

    :param text: Passage text
    :type text: str
    :return: Inclusive ``(start, end)`` verse numbers, or None when there is no leading number.
    :rtype: tuple[int, int] or None

    >>> leading_superscript_span('¹-² Before anything else existed')
    (1, 2)
    >>> leading_superscript_span('³ He created')
    (3, 3)
    >>> leading_superscript_span('No number') is None
    True
    >>> leading_superscript_span('¹-') is None
    True
    >>> leading_superscript_span('³-¹ Earlier') is None
    True
    """
    stripped = text.lstrip()
    first = _read_superscript_digits(stripped, 0)
    if first is None:
        return None
    start, index = first
    if index < len(stripped) and stripped[index] in '-⁻–—':
        second = _read_superscript_digits(stripped, index + 1)
        if second is None or second[0] < start:
            return None
        return start, second[0]
    return start, start


def organise_numbered_passages(passage_list, passage_from=1, max_gap=30):
    """
    Key passage strings by the superscript verse number they start with, and fill gaps.

    Bible Gateway omits some verses entirely. The next verse then carries a higher number, and the
    missing numbers are stored as empty strings so later verses keep their real numbers. A printed
    range such as ``¹-²`` is stored under every verse in the range, which is what a search for each
    of those verses returns. A jump larger than ``max_gap`` is treated as a numbering failure and
    is not filled.

    :param passage_list: Passage strings in the order Bible Gateway returned them
    :type passage_list: list
    :param passage_from: Verse number of the first requested passage
    :type passage_from: int
    :param max_gap: Largest omitted run, or range, that will be expanded
    :type max_gap: int
    :return: Passages keyed by verse number
    :rtype: dict

    >>> organise_numbered_passages(['¹ In', '² the', '⁴ beginning'])
    {1: '¹ In', 2: '² the', 3: '', 4: '⁴ beginning'}
    >>> organise_numbered_passages(['¹-² Both', '³ Next'])
    {1: '¹-² Both', 2: '¹-² Both', 3: '³ Next'}
    >>> organise_numbered_passages(['No number'])
    {1: 'No number'}
    >>> organise_numbered_passages(['³ Later', '² Earlier'])
    {1: '', 2: '', 3: '³ Later', 4: '² Earlier'}
    >>> organise_numbered_passages(['¹-⁴⁰ Wide'], max_gap=5)
    {1: '¹-⁴⁰ Wide'}
    """
    passages = {}
    expected = passage_from
    for passage in passage_list:
        span = leading_superscript_span(passage)
        if span is None or span[0] < expected or span[1] - expected > max_gap:
            start = end = expected
        else:
            start, end = span
            if start > expected:
                for missing in range(expected, start):
                    passages[missing] = ''
        for number in range(start, end + 1):
            passages[number] = passage
        expected = end + 1
    return passages


def italicise_latin_letters(text):
    """
    Convert Latin letters to their Unicode mathematical italic forms.

    Digits, punctuation and other scripts are left unchanged, because they have no italic code point.
    An italic small h is the Planck-constant character, which is the code point Unicode assigns in place of
    the missing mathematical italic h.

    :param text: String to process
    :type text: str
    :return: String with Latin letters italicised
    :rtype: str

    >>> italicise_latin_letters('was')
    '𝑤𝑎𝑠'
    >>> italicise_latin_letters('“Eli,”')
    '“𝐸𝑙𝑖,”'
    >>> italicise_latin_letters('sabachthani')
    '𝑠𝑎𝑏𝑎𝑐ℎ𝑡ℎ𝑎𝑛𝑖'
    >>> italicise_latin_letters('⁶ 1')
    '⁶ 1'
    """
    italic_text = []
    for character in text:
        if 'A' <= character <= 'Z':
            italic_text.append(chr(0x1D434 + ord(character) - ord('A')))
        elif character == 'h':
            # U+1D455 is unassigned; the italic small h lives at U+210E.
            italic_text.append('\u210e')
        elif 'a' <= character <= 'z':
            italic_text.append(chr(0x1D44E + ord(character) - ord('a')))
        else:
            italic_text.append(character)
    return ''.join(italic_text)


def get_page(url, retry_count=3, retry_delay=2):
    """
    A helper function that returns the contents of a web page.

    :param url: Page URL to obtain
    :type url: str
    :param retry_count: Number of attempts to resend the request if it fails after the first try
    :type retry_count: int
    :param retry_delay: Number of seconds to wait before retrying a request. This increases after every retry.
    :type retry_delay: int
    :return: Page contents. Raises an error if the web page could not be loaded for any reason.
    :rtype: str

    >>> get_page('https://www.biblegateway.com')
    b'<!DOCTYPE html>...'
    >>> get_page('https://www.randomwebsite.com', retry_count=0)
    Traceback (most recent call last):
    ...
    urllib.error.URLError: <urlopen error ...>
    >>> get_page('https://www.python.org/meaningless/', retry_count=2, retry_delay=1)
    Traceback (most recent call last):
    ...
    urllib.error.HTTPError: HTTP Error 404: Not Found
    """
    # Cap the values to ensure the function isn't suspended for an eternity, but still attempts at least once
    retries = get_capped_integer(retry_count, 0, 10)
    delay = get_capped_integer(retry_delay, 0, 30)
    delay_multiplier = 2
    # The extra addition to the range end is to account for the initial request
    for retry in range(0, retries + 1):
        try:
            with urlopen(url) as response:
                return response.read()
        except URLError as exception:
            if retry < retries:
                sleep(delay)
                delay *= delay_multiplier
                continue
            raise exception


def superscript_numbers(text, remove_brackets=True):
    """
    A helper function that converts a string's numeric characters into their superscript Unicode variations

    :param text: String to process
    :type text: str
    :param remove_brackets: If True, removes bracket characters that would be considered non-standard formatting.
                            Mostly used to handle the case of empty passages such as Luke 17:36. Defaults to True.
    :type remove_brackets: bool
    :rtype: str

    >>> superscript_numbers('[0123456789]')
    '⁰¹²³⁴⁵⁶⁷⁸⁹'
    >>> superscript_numbers('Antidisestablishmentarianism')
    'Antidisestablishmentarianism'
    >>> superscript_numbers('[7]', False)
    '[⁷]'
    """
    superscript_text = text
    if remove_brackets:
        # The strip method can't be relied on here, as the string itself can be space padded at times.
        # Using sequential replacements should be OK, unless there are more characters to handle.
        superscript_text = superscript_text.replace('[', '').replace(']', '').replace('(', '').replace(')', '')
    superscript_translation_table = superscript_text.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹')
    return superscript_text.translate(superscript_translation_table)


def remove_superscript_numbers_in_passage(text):
    """
    A helper function that removes all superscript numbers with optional trailing space from a given string.
    Mainly used to hide passage numbers in a given block of text.

    :param text: String to process
    :type text: str
    :return: String with the superscript numbers that have a trailing space removed
    :rtype: str

    >>> remove_superscript_numbers_in_passage('⁰ ¹ ² ³ ⁴ ⁵ ⁶ ⁷ ⁸ ⁹ ')
    ''
    >>> remove_superscript_numbers_in_passage('E=mc²')
    'E=mc'
    """
    return re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹]+\s?', '', text)


def get_capped_integer(number, min_value=1, max_value=100):
    """
    A helper function to limit an integer between an upper and lower bound

    :param number: Number to keep limited
    :type number: int or str
    :param min_value: Lowest possible value assigned when number is lower than this
    :type min_value: int or str
    :param max_value: Highest possible value assigned when number is larger than this
    :type max_value: int or str
    :return: Integer that adheres to min_value <= number <= max_value
    :rtype: int

    >>> get_capped_integer(42)
    42
    >>> get_capped_integer(0, min_value=7)
    7
    >>> get_capped_integer(42, max_value=7)
    7
    >>> get_capped_integer('0', min_value='7')
    7
    >>> get_capped_integer('42', max_value='7')
    7
    """
    return min(max(int(number), int(min_value)), int(max_value))


def dict_keys_to_sorted_list(keys):
    """
    A helper function that converts a dictionary's keys to a sorted list.

    :param keys: Dictionary keys
    :type keys: object
    :return: Dictionary keys casted as a sorted list
    :rtype: list

    >>> dict_keys_to_sorted_list({4: '', 2: '', 7: ''}.keys())
    [2, 4, 7]
    >>> dict_keys_to_sorted_list({'4': '', '2': '', '7': ''}.keys())
    ['2', '4', '7']
    """
    def key_sorting_function(key):
        # An inner sorting function that is primarily used for sorting numeric keys or strings of numeric characters.
        # TODO Sorting on string keys with actual alphabetic characters requires additional logic and doctests
        return int(key)

    sorted_keys = list(keys)
    sorted_keys.sort(key=key_sorting_function)
    return sorted_keys


def get_translation_language(translation):
    """
    A helper function to provide the language used in a given Bible translation

    :param translation: Translation code for the particular passage. For example, 'NIV', 'ESV', 'NLT'
    :type translation: str
    :return: Language used as a string. Empty string if the translation is not supported.
    :rtype: str

    >>> get_translation_language('NIV')
    'English'
    >>> get_translation_language('RVA')
    'Español'
    >>> get_translation_language('mounce')
    'English'
    >>> get_translation_language('msg')
    ''
    """
    bible_translation = translation.upper()
    if bible_translation in BIBLE_TRANSLATIONS.keys():
        return BIBLE_TRANSLATIONS[bible_translation]['Language']
    return ''


def get_minimal_copyright_text(translation):
    """
    A helper function to provide the minimal recommended copyright text as per the Bible Gateway Terms of Use Agreement
    when quoting passages for non-commercial use.

    :param translation: Translation code for the particular passage. For example, 'NIV', 'ESV', 'NLT'
    :type translation: str
    :return: Minimal copyright text as a string. Empty string if the translation is not supported.
    :rtype: str

    >>> get_minimal_copyright_text('NIV')
    '(NIV)'
    >>> get_minimal_copyright_text('mounce')
    '(mounce)'
    >>> get_minimal_copyright_text('msg')
    ''
    """
    bible_translation = translation.upper()
    if bible_translation in BIBLE_TRANSLATIONS.keys():
        return f'({translation})'
    return ''


def get_translation_copyright(translation):
    """
    A helper function to provide the copyright link for a given Bible translation

    :param translation: Translation code for the particular passage. For example, 'NIV', 'ESV', 'NLT'
    :type translation: str
    :return: Copyright link used as a string. Empty string if the translation is not supported.
    :rtype: str

    >>> get_translation_copyright('NIV')
    'https://www.biblegateway.com/versions/new-international-version-niv-bible/#copy'
    >>> get_translation_copyright('RVA')
    'https://www.biblegateway.com/versions/Reina-Valera-Antigua-RVA-Biblia/#copy'
    >>> get_translation_copyright('mounce')
    'https://www.biblegateway.com/versions/Mounce-Reverse-Interlinear-New-Testament/#copy'
    >>> get_translation_copyright('msg')
    ''
    """
    bible_translation = translation.upper()
    if bible_translation in BIBLE_TRANSLATIONS.keys():
        return BIBLE_TRANSLATIONS[bible_translation]['Copyright']
    return ''


def unicode_to_ascii_punctuation(text):
    """
    A helper function to convert certain punctuation characters from Unicode to ASCII

    :param text: String to process
    :type text: str
    :return: String with ASCII punctuation where relevant
    :rtype: str

    >>> unicode_to_ascii_punctuation('‘GG’')
    "'GG'"
    >>> unicode_to_ascii_punctuation('“G—G”')
    '"G-G"'
    >>> unicode_to_ascii_punctuation('GG')
    'GG'
    >>> unicode_to_ascii_punctuation('⁰')
    '⁰'
    """
    punctuation_map = text.maketrans('“‘—’”', '"\'-\'"')
    return text.translate(punctuation_map)


def cast_to_str_or_int(text, cast_to_str):
    """
    A helper function to convert a given input to either a string or an integer.

    :param text: Input text
    :type text: int or str
    :param cast_to_str: When True, input text is cast to a string. When False, input is cast to an integer.
    :type cast_to_str: bool
    :return: A string or integer representation of the input string
    :rtype: int (str if cast_to_str is True)

    >>> cast_to_str_or_int('Tri-Beam', True)
    'Tri-Beam'
    >>> cast_to_str_or_int('42', False)
    42
    >>> cast_to_str_or_int('42', True)
    '42'
    >>> cast_to_str_or_int(42, False)
    42
    >>> cast_to_str_or_int(42, True)
    '42'
    >>> cast_to_str_or_int('Tri-Beam', False)
    'Tri-Beam'
    """
    if not cast_to_str:
        # Input text that cannot be cast to an integer are instead cast to a string
        try:
            return int(text)
        except ValueError:
            pass
    return str(text)


def get_bible_data_for_language(language, mode=0, edition=None):
    """
    A helper function to return miscellaneous Bible data for a particular supported language

    :param language: Language
    :type language: str
    :param mode: Numeric value corresponding to a specific data set. Defaults to 0.
                 0 = Old and New Testaments
                 1 = New Testament only
                 2 = Old Testament only
    :type mode: int
    :param edition: Optional book-name edition when a language has more than one published naming
                    scheme. ``'thgnt'`` selects the Tyndale House Greek titles. Defaults to None.
    :type edition: str or None
    :return: Dictionary containing Bible data relating to a particular supported language
    :rtype: dict

    >>> get_bible_data_for_language('English')
    {'Language': 'English', 'Books': {...'Ruth': 4...}
    >>> get_bible_data_for_language('English', mode=1)
    {'Language': 'English', 'Books': {'Matthew': 28...}
    >>> get_bible_data_for_language('Español')
    {'Language': 'Español', 'Books': {...'Rut': 4...}
    >>> get_bible_data_for_language('Saiyan')
    {'Language': 'Saiyan', 'Books': {}}
    >>> get_bible_data_for_language('Hebrew', mode=2)['Books']['יואל']
    4
    >>> get_bible_data_for_language('Greek', mode=1)['Books']['ΚΑΤΑ ΙΩΑΝΝΗΝ']
    21
    >>> get_bible_data_for_language('Greek', edition='thgnt')['Books']['ΕΥΑΓΓΕΛΙΟΝ ΚΑΤΑ ΙΩΑΝΝΗΝ']
    21
    """
    bible_language = language.title()

    # This is a general mapping of books and their total chapters applicable to most translations of a specific
    # language. Apocrypha books are not listed, partly because their total chapters vary between translations but
    # mostly due to these books not being officially supported.
    bible_book_mapping = {
        'English': {
            'OT': {
                'Genesis': 50,
                'Exodus': 40,
                'Leviticus': 27,
                'Numbers': 36,
                'Deuteronomy': 34,
                'Joshua': 24,
                'Judges': 21,
                'Ruth': 4,
                '1 Samuel': 31,
                '2 Samuel': 24,
                '1 Kings': 22,
                '2 Kings': 25,
                '1 Chronicles': 29,
                '2 Chronicles': 36,
                'Ezra': 10,
                'Nehemiah': 13,
                'Esther': 10,
                'Job': 42,
                'Psalm': 150,
                'Proverbs': 31,
                'Ecclesiastes': 12,
                'Song Of Songs': 8,
                'Isaiah': 66,
                'Jeremiah': 52,
                'Lamentations': 5,
                'Ezekiel': 48,
                'Daniel': 12,
                'Hosea': 14,
                'Joel': 3,
                'Amos': 9,
                'Obadiah': 1,
                'Jonah': 4,
                'Micah': 7,
                'Nahum': 3,
                'Habakkuk': 3,
                'Zephaniah': 3,
                'Haggai': 2,
                'Zechariah': 14,
                'Malachi': 4
            },
            'NT': {
                'Matthew': 28,
                'Mark': 16,
                'Luke': 24,
                'John': 21,
                'Acts': 28,
                'Romans': 16,
                '1 Corinthians': 16,
                '2 Corinthians': 13,
                'Galatians': 6,
                'Ephesians': 6,
                'Philippians': 4,
                'Colossians': 4,
                '1 Thessalonians': 5,
                '2 Thessalonians': 3,
                '1 Timothy': 6,
                '2 Timothy': 4,
                'Titus': 3,
                'Philemon': 1,
                'Hebrews': 13,
                'James': 5,
                '1 Peter': 5,
                '2 Peter': 3,
                '1 John': 5,
                '2 John': 1,
                '3 John': 1,
                'Jude': 1,
                'Revelation': 22
            }
        },
        'Español': {
            'OT': {
                'Génesis': 50,
                'Éxodo': 40,
                'Levítico': 27,
                'Números': 36,
                'Deuteronomio': 34,
                'Josué': 24,
                'Jueces': 21,
                'Rut': 4,
                '1 Samuel': 31,
                '2 Samuel': 24,
                '1 Reyes': 22,
                '2 Reyes': 25,
                '1 Crónicas': 29,
                '2 Crónicas': 36,
                'Esdras': 10,
                'Nehemías': 13,
                'Ester': 10,
                'Job': 42,
                'Salmos': 150,
                'Proverbios': 31,
                'Eclesiastés': 12,
                'Cantares': 8,
                'Isaías': 66,
                'Jeremías': 52,
                'Lamentaciones': 5,
                'Ezequiel': 48,
                'Daniel': 12,
                'Oseas': 14,
                'Joel': 3,
                'Amós': 9,
                'Abdías': 1,
                'Jonás': 4,
                'Miqueas': 7,
                'Nahúm': 3,
                'Habacuc': 3,
                'Sofonías': 3,
                'Hageo': 2,
                'Zacarías': 14,
                'Malaquías': 4
            },
            'NT': {
                'Mateo': 28,
                'Marcos': 16,
                'Lucas': 24,
                'Juan': 21,
                'Hechos': 28,
                'Romanos': 16,
                '1 Corintios': 16,
                '2 Corintios': 13,
                'Gálatas': 6,
                'Efesios': 6,
                'Filipenses': 4,
                'Colosenses': 4,
                '1 Tesalonicenses': 5,
                '2 Tesalonicenses': 3,
                '1 Timoteo': 6,
                '2 Timoteo': 4,
                'Tito': 3,
                'Filemón': 1,
                'Hebreos': 13,
                'Santiago': 5,
                '1 Pedro': 5,
                '2 Pedro': 3,
                '1 Juan': 5,
                '2 Juan': 1,
                '3 Juan': 1,
                'Judas': 1,
                'Apocalipsis': 22
            }
        }
    }

    # Hebrew and Greek titles come from Bible Gateway's own book lists. Greek has two naming schemes.
    bible_book_mapping['Hebrew'] = {
        'OT': WLC_BOOKS,
        'NT': HHH_BOOKS,
    }
    greek_nt = THGNT_BOOKS if str(edition).lower() == 'thgnt' else GREEK_BOOKS
    bible_book_mapping['Greek'] = {
        'OT': {},
        'NT': greek_nt,
    }

    if bible_language in bible_book_mapping.keys():
        if mode == 1:
            bible_books = bible_book_mapping[bible_language]['NT']
        elif mode == 2:
            bible_books = bible_book_mapping[bible_language]['OT']
        else:
            # Default to all information when the mode doesn't match one of the preset data sets
            bible_books = {**bible_book_mapping[bible_language]['OT'], **bible_book_mapping[bible_language]['NT']}
    else:
        # Unsupported language
        bible_books = {}

    # Copy so a caller cannot mutate the shared Hebrew or Greek catalogues.
    return {
         'Language': bible_language,
         'Books': dict(bible_books)
    }


def _build_translation(code, language, slug, mode=0, edition=None, aliases=None, books=None):
    """
    Assemble one entry of BIBLE_TRANSLATIONS.

    Chapter-count overrides and deuterocanonical books discovered on the Bible Gateway book list
    are applied from the catalogues in translation_data. Native book tables (Hebrew, Greek, OJB)
    are passed in directly because they do not share the English names.
    """
    if books is None:
        data = get_bible_data_for_language(language, mode, edition)
        book_map = data['Books']
        language_name = data['Language']
    else:
        book_map = dict(books)
        language_name = language
    for name, count in ENGLISH_CHAPTER_OVERRIDES.get(code, {}).items():
        book_map[name] = count
    book_map.update(EXTRA_BOOKS.get(code, {}))
    entry = {
        'Language': language_name,
        'Books': book_map,
        BIBLE_KEY_COPYRIGHT: copyright_url(slug),
    }
    if aliases:
        # Copy so editions that share a naming scheme do not share one mutable alias table.
        entry['Aliases'] = dict(aliases)
    return entry


BIBLE_KEY_COPYRIGHT = 'Copyright'
BIBLE_TRANSLATIONS = {
    # English
    'AMP': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Amplified-Bible-AMP/#copy',
    },
    'ASV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/American-Standard-Version-ASV-Bible/#copy'
    },
    'AKJV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Authorized-King-James-Version-AKJV-Bible/#copy'
    },
    'BRG': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/BRG-Bible/#copy'
    },
    'CSB': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Christian-Standard-Bible-CSB/#copy'
    },
    'EHV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Evangelical-Heritage-Version-EHV-Bible/#copy'
    },
    'ESV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/English-Standard-Version-ESV-Bible/#copy'
    },
    'ESVUK': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/English-Standard-Version-Anglicised-ESV-Bible/#copy'
    },
    'GNV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/1599-Geneva-Bible-GNV/#copy'
    },
    'GW': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/GODS-WORD-Translation-GW-Bible/#copy'
    },
    'ISV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/International-Standard-Version-ISV-Bible/#copy'
    },
    'JUB': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Jubilee-Bible-2000-JUB/#copy'
    },
    'KJV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/King-James-Version-KJV-Bible/#copy'
    },
    'KJ21': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/21st-Century-King-James-Version-KJ21-Bible/#copy'
    },
    'LEB': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Lexham-English-Bible-LEB/#copy'
    },
    'LSB': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Legacy-Standard-Bible-LSB-Bible/#copy'
    },
    'MEV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Modern-English-Version-MEV-Bible/#copy'
    },
    'NASB': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/New-American-Standard-Bible-NASB/#copy'
    },
    'NASB1995': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/New-American-Standard-Bible-NASB1995/#copy'
    },
    'NET': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/New-English-Translation-NET-Bible/#copy'
    },
    'NIV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/new-international-version-niv-bible/#copy'
    },
    'NIVUK': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/New-International-Version-UK-NIVUK-Bible/#copy'
    },
    'NKJV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/New-King-James-Version-NKJV-Bible/#copy'
    },
    'NLT': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/New-Living-Translation-NLT-Bible/#copy'
    },
    'NLV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/New-Life-Version-NLV-Bible/#copy'
    },
    'NOG': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Names-of-God-NOG-Bible/#copy'
    },
    'NRSV': {
        **get_bible_data_for_language('English'),  # Contains Apocrypha books that are currently omitted,
        # If you try to visit https://www.biblegateway.com/versions/New-Revised-Standard-Version-NRSV-Bible/#copy
        # you will be redirected to the NRSVUE translation
        BIBLE_KEY_COPYRIGHT:
            'https://www.biblegateway.com/versions/New-Revised-Standard-Version-Updated-Edition-NRSVue-Bible/#copy'
    },
    'NRSVUE': {
        **get_bible_data_for_language('English'),  # Contains Apocrypha books that are currently omitted
        BIBLE_KEY_COPYRIGHT:
            'https://www.biblegateway.com/versions/New-Revised-Standard-Version-Updated-Edition-NRSVue-Bible/#copy'
    },
    'RSV': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Revised-Standard-Version-RSV-Bible/#copy'
    },
    'WEB': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/World-English-Bible-WEB/#copy'
    },
    'YLT': {
        **get_bible_data_for_language('English'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Youngs-Literal-Translation-YLT-Bible/#copy'
    },
    # Further English editions from the Bible Gateway version list. Deuterocanonical books and
    # chapter counts that differ from the NIV (Jewish or Catholic verse divisions) come from
    # that edition's own book list.
    'AMPC': _build_translation('AMPC', 'English', 'Amplified-Bible-Classic-Edition-AMPC'),
    'CEB': _build_translation('CEB', 'English', 'Common-English-Bible-CEB'),
    'CEV': _build_translation('CEV', 'English', 'Contemporary-English-Version-CEV-Bible'),
    'CSBA': _build_translation('CSBA', 'English', 'Christian-Standard-Bible-Anglicised-CSBA-Bible'),
    'DARBY': _build_translation('DARBY', 'English', 'Darby-Translation-Bible'),
    'DLNT': _build_translation('DLNT', 'English', 'Disciples-Literal-New-Testament-DLNT', mode=1),
    'DRA': _build_translation('DRA', 'English', 'Douay-Rheims-1899-American-Edition-DRA-Bible'),
    'EASY': _build_translation('EASY', 'English', 'EasyEnglish-Bible-EASY'),
    'ERV': _build_translation('ERV', 'English', 'Easy-to-Read-Version-ERV-Bible'),
    'EXB': _build_translation('EXB', 'English', 'Expanded-Bible-EXB'),
    'GNT': _build_translation('GNT', 'English', 'Good-News-Translation-GNT-Bible'),
    'HCSB': _build_translation('HCSB', 'English', 'Holman-Christian-Standard-Bible-HCSB'),
    'ICB': _build_translation('ICB', 'English', 'International-Childrens-Bible-ICB'),
    'MOUNCE': _build_translation('MOUNCE', 'English', 'Mounce-Reverse-Interlinear-New-Testament', mode=1),
    'NABRE': _build_translation('NABRE', 'English', 'New-American-Bible-Revised-Edition-NABRE-Bible'),
    'NCB': _build_translation('NCB', 'English', 'New-Catholic-Bible-NCB-Bible'),
    'NCV': _build_translation('NCV', 'English', 'New-Century-Version-NCV-Bible'),
    'NIRV': _build_translation('NIRV', 'English', 'New-International-Readers-Version-NIRV-Bible'),
    'NRSVA': _build_translation('NRSVA', 'English', 'New-Revised-Standard-Version-Anglicised-NRSVA-Bible'),
    'NRSVACE': _build_translation('NRSVACE', 'English',
                                 'New-Revised-Standard-Version-Anglicised-Catholic-Edition-NRSVACE-Bible'),
    'NRSVCE': _build_translation('NRSVCE', 'English',
                                'New-Revised-Standard-Version-Catholic-Edition-NRSVCE-Bible'),
    'NTFE': _build_translation('NTFE', 'English', 'New-Testament-for-Everyone-NTFE', mode=1),
    'OJB': _build_translation('OJB', 'English', 'Orthodox-Jewish-Bible-OJB',
                              aliases=OJB_ALIASES, books=OJB_BOOKS),
    'RGT': _build_translation('RGT', 'English', 'Revised-Geneva-Translation-RGT-Bible'),
    'RSVCE': _build_translation('RSVCE', 'English', 'Revised-Standard-Version-Catholic-Edition-RSVCE-Bible'),
    'TLB': _build_translation('TLB', 'English', 'The-Living-Bible-TLB'),
    'TLV': _build_translation('TLV', 'English', 'Tree-of-Life-Version-TLV-Bible'),
    'VOICE': _build_translation('VOICE', 'English', 'The-Voice-Bible'),
    'WE': _build_translation('WE', 'English', 'Worldwide-English-New-Testament-WE', mode=1),
    'WYC': _build_translation('WYC', 'English', 'Wycliffe-Bible-WYC'),
    # Hebrew. Book names are the ones Bible Gateway publishes. English names are aliases.
    'HHH': _build_translation('HHH', 'Hebrew', 'Habrit-Hakhadasha-Haderekh', mode=1, aliases=HHH_ALIASES),
    'WLC': _build_translation('WLC', 'Hebrew', 'The-Westminster-Leningrad-Codex-WLC', mode=2,
                              aliases=WLC_ALIASES),
    # Greek New Testament editions. SBLGNT, TR1550, TR1894 and WHNU share one set of titles.
    # THGNT publishes a different set, including different spellings.
    'SBLGNT': _build_translation('SBLGNT', 'Greek', 'SBL-Greek-New-Testament-SBLGNT', mode=1,
                                 aliases=GREEK_ALIASES),
    'THGNT': _build_translation('THGNT', 'Greek', 'Tyndale-House-Greek-New-Testament', mode=1,
                                edition='thgnt', aliases=THGNT_ALIASES),
    'TR1550': _build_translation('TR1550', 'Greek', '1550-Stephanus-Greek-New-Testament-TR1550', mode=1,
                                 aliases=GREEK_ALIASES),
    'TR1894': _build_translation('TR1894', 'Greek', '1894-Scrivener-Greek-New-Testament-TR1894', mode=1,
                                 aliases=GREEK_ALIASES),
    'WHNU': _build_translation('WHNU', 'Greek', '1881-Westcott-Hort-Greek-New-Testament-WHNU', mode=1,
                               aliases=GREEK_ALIASES),
    # Spanish. The Reina-Valera Antigua entry predates the other-language catalogue and keeps its
    # curated book list. English names are added with the other editions below.
    'RVA': {
        **get_bible_data_for_language('Español'),
        BIBLE_KEY_COPYRIGHT: 'https://www.biblegateway.com/versions/Reina-Valera-Antigua-RVA-Biblia/#copy'
    }
}


def _register_other_language_editions():
    """
    Add the Bible Gateway editions whose book lists are published in another language.

    An edition that is already present, such as RVA, keeps its book list. English names are attached
    as aliases when they differ from the published name, so a caller can ask for John or Juan.
    """
    for code, language, slug, list_key in OTHER_LANGUAGE_EDITIONS:
        book_map = {}
        aliases = {}
        for book_id, name, chapters in BOOK_LISTS[list_key]:
            book_map[name] = chapters
            english = ENGLISH_BOOK_NAMES[book_id]
            if _fold_book_name(english) != _fold_book_name(name):
                aliases[english] = name
        if code in BIBLE_TRANSLATIONS:
            BIBLE_TRANSLATIONS[code].setdefault('Aliases', {}).update(aliases)
            continue
        BIBLE_TRANSLATIONS[code] = {
            'Language': language,
            'Books': book_map,
            BIBLE_KEY_COPYRIGHT: copyright_url(slug),
            'Aliases': aliases,
        }


_register_other_language_editions()
'''
The mapping of supported translations and associated Bible data. English book names are the common variant
(for example 'Song Of Songs' rather than 'Song Of Solomon'). Hebrew, Greek and the other-language editions
use the book names Bible Gateway publishes, and also accept the English names. Editions that publish
deuterocanonical books include those books under the names and chapter counts of that edition.
NRSV and NRSVUE still omit them; the experimental NRSVUE Apocrypha extractor covers that one edition.
'''

if __name__ == "__main__":  # pragma: no cover
    # Run this section when run as a standalone script. Don't run this part when being imported.
    import doctest
    doctest.testmod(verbose=True, optionflags=doctest.ELLIPSIS)
