import hashlib
import json
import os
import unittest
import sys
sys.path.append('../')
from meaningless import WebExtractor, JSONDownloader, JSONExtractor, InvalidSearchError
from meaningless.utilities import common, json_file_interface


# Editions whose Bible Gateway copyright notice places the text in the public domain, plus KJV, YLT and RVA,
# which this project treats as public domain. Every other edition stores SHA-256 digests of whole chapters in
# copyrighted_chapter_digests.json.
_PUBLIC_DOMAIN_TRANSLATIONS = frozenset({
    'ALB', 'ASV', 'BULG', 'CEI', 'CHR', 'CUV', 'CUVS', 'DARBY', 'DNB1930', 'DRA', 'KAR', 'KJV',
    'LUTH1545', 'MAORI', 'R1933', 'RUSV', 'RVA', 'SV1917', 'TR1550', 'TR1894', 'UKR', 'WEB', 'WHNU',
    'WLC', 'YLT',
})

# Verses that some editions omit or print only as a number. Each entry is the English book, the Spanish book,
# and the chapter/verse pairs to compare after the downloader has numbered that chapter.
_OMITTED_PASSAGE_CHECKS = (
    ('Matthew', 'Mateo', ((9, 34), (12, 47), (17, 21), (18, 11), (21, 44), (23, 14))),
    ('Mark', 'Marcos', ((7, 16), (9, 44), (9, 46), (11, 26), (15, 28), (16, 9), (16, 20))),
    ('Luke', 'Lucas', ((17, 36), (22, 20), (22, 43), (22, 44), (23, 17), (24, 12), (24, 40))),
    ('John', 'Juan', ((5, 4), (7, 53), (8, 11))),
    ('Acts', 'Hechos', ((8, 37), (15, 34), (24, 7), (28, 29))),
    ('Romans', 'Romanos', ((16, 24),)),
)

# Baseline chapter used when a copyrighted edition is checked with digests instead of verse text.
_COPYRIGHTED_BASELINE_CHAPTER = ('Revelation', 21)
_COPYRIGHTED_CHAPTER_DIGESTS_PATH = './static/system_tests_bible_translations/copyrighted_chapter_digests.json'
_COPYRIGHTED_CHAPTER_DIGESTS = None


def _copyrighted_chapter_digests():
    global _COPYRIGHTED_CHAPTER_DIGESTS
    if _COPYRIGHTED_CHAPTER_DIGESTS is None:
        with open(_COPYRIGHTED_CHAPTER_DIGESTS_PATH, 'r', encoding='utf-8') as file:
            _COPYRIGHTED_CHAPTER_DIGESTS = json.load(file)
    return _COPYRIGHTED_CHAPTER_DIGESTS


class UnitTests(unittest.TestCase):

    # Note: Tests will only be run if they are prefixed with test_ in their method name.
    #       All other methods will simply be interpreted as test helper functions.

    def check_with_static_passage_contents(self, translation, book, chapter=1, passage=1, actual_result='',
                                           is_baseline=False):
        """
        Checks that a given passage result matches the expected data in a corresponding static file

        :param translation: Translation code for the tests. For example, 'NIV', 'ESV', 'NLT'
        :type translation: str
        :param book: Name of the book. Dual-purposed as the baseline test index when is_baseline is True.
        :type book: str
        :param chapter: Chapter number. Defaults to 1.
        :type chapter: int
        :param passage: Passage number. Defaults to 1.
        :type passage: int
        :param actual_result: Passage result from an extractor. Defaults to the empty string
        :type actual_result: str
        :param is_baseline: Indicates whether a baseline passage is in use. Defaults to False.
        :type is_baseline: bool
        """
        if is_baseline:
            # Baseline passages use a more generic file name, since the intention is to test a specific passage type.
            # The book is re-purposed as the baseline test index so that the parameters are still fairly intuitive
            # when invoking this method.
            static_file = f'./static/system_tests_bible_translations/{translation}/passage_baseline_{book}.txt'
        else:
            static_file = f'./static/system_tests_bible_translations/{translation}/' \
                          f'passage_{book}_{chapter}_{passage}.txt'
        with open(static_file, 'r', encoding='utf-8') as file:
            contents = file.read()
        self.assertEqual(contents, actual_result, 'Passage is incorrect')

    def check_baseline_passages(self, translation, translation_contains_ot=True, translation_contains_nt=True):
        """
        Checks that a translation can return the correct results for a basic set of passages

        :param translation: Translation code for the tests. For example, 'NIV', 'ESV', 'NLT'
        :type translation: str
        :param translation_contains_ot: Indicates if the translation contains the Old Testament. Defaults to True.
        :type translation_contains_ot: bool
        :param translation_contains_nt: Indicates if the translation contains the New Testament. Defaults to True.
        :type translation_contains_nt: bool
        """
        if translation not in _PUBLIC_DOMAIN_TRANSLATIONS:
            self._check_committed_chapter_digest(translation)
            return
        bible = WebExtractor(translation=translation)

        def search_passage(passage_name):
            # A verse the edition does not publish at all, such as John 7:53 in SBLGNT, has no passage page.
            try:
                return bible.search(passage_name)
            except InvalidSearchError:
                return ''

        # Searching is language independent, so any translation can search using the English book names
        ot_placeholder = '__OLD_TESTAMENT_IS_NOT_AVAILABLE__'
        nt_placeholder = '__NEW_TESTAMENT_IS_NOT_AVAILABLE__'
        actual_passage_results = [
            search_passage('Revelation 21:25') if translation_contains_nt else nt_placeholder,
            search_passage('Matthew 1:1 - 3') if translation_contains_nt else nt_placeholder,
            search_passage('Nehemiah 7:40 - 42') if translation_contains_ot else ot_placeholder,
            search_passage('Psalm 32:4') if translation_contains_ot else ot_placeholder,
            search_passage('John 7:53') if translation_contains_nt else nt_placeholder,
            search_passage('Psalm 83') if translation_contains_ot else ot_placeholder
        ]
        for expected_passage_index in range(0, len(actual_passage_results)):
            passage_result = actual_passage_results[expected_passage_index]
            if passage_result in (ot_placeholder, nt_placeholder):
                # The translation doesn't contain this testament, so no search was conducted
                continue
            self.check_with_static_passage_contents(translation, str(expected_passage_index),
                                                    actual_result=passage_result,
                                                    is_baseline=True)

    def check_omitted_passages(self, translation):
        """
        Checks that a translation can return the correct results for all known passages which can be omitted.

        Only the chapters that contain those passages are downloaded. The downloader still numbers every verse in
        each of those chapters, which is what keeps an omitted verse aligned with its passage number.

        :param translation: Translation code for the tests. For example, 'NIV', 'ESV', 'NLT'
        :type translation: str
        """
        # The downloader always fetches whole chapters for these checks. Public-domain editions compare the
        # individual verses. Copyrighted editions compare a SHA-256 of each chapter instead of storing text.
        download_path = f'./tmp/check_omitted_passages/{translation}'
        os.makedirs(download_path, exist_ok=True)
        downloader = JSONDownloader(translation=translation, enable_multiprocessing=False, get_raw_output=True,
                                    default_directory=download_path)
        use_spanish_names = common.get_translation_language(translation) == 'Español'
        for english_book, spanish_book, verse_pairs in _OMITTED_PASSAGE_CHECKS:
            book = spanish_book if use_spanish_names else english_book
            chapters = sorted({chapter for chapter, _passage in verse_pairs})
            document = None
            for chapter in chapters:
                chapter_document = downloader.download_chapter(book, chapter)
                if document is None:
                    document = chapter_document
                else:
                    document[book].update(chapter_document[book])
            json_file_interface.write(os.path.join(download_path, f'{book}.json'), document)

        bible = JSONExtractor(translation=translation, default_directory=download_path)
        if translation in _PUBLIC_DOMAIN_TRANSLATIONS:
            for english_book, spanish_book, verse_pairs in _OMITTED_PASSAGE_CHECKS:
                book = spanish_book if use_spanish_names else english_book
                for chapter, passage in verse_pairs:
                    self.check_with_static_passage_contents(translation, book, chapter, passage,
                                                            bible.get_passage(book, chapter, passage), False)
            return

        for english_book, spanish_book, verse_pairs in _OMITTED_PASSAGE_CHECKS:
            book = spanish_book if use_spanish_names else english_book
            for chapter in sorted({chapter for chapter, _passage in verse_pairs}):
                self._assert_chapter_digest(translation, book, chapter, bible.get_chapter(book, chapter))

    def _check_committed_chapter_digest(self, translation):
        """
        Fetch one whole chapter and compare its SHA-256 digest with the committed fixture.

        The chapter text is not stored. A verse-only request still downloads nearly a full page, so the
        baseline hashes Revelation 21 instead of a single passage from that chapter.
        """
        book, chapter = _COPYRIGHTED_BASELINE_CHAPTER
        if common.get_chapter_count(book, translation) <= 0:
            self.fail(f'{translation} has no committed baseline chapter')
        bible = WebExtractor(translation=translation)
        try:
            # Search with the English book name. Some editions reject their local abbreviation for
            # Revelation while still accepting the English title for the same chapter.
            actual_result = bible.search(f'{book} {chapter}')
        except InvalidSearchError:
            actual_result = ''
        self._assert_chapter_digest(translation, book, chapter, actual_result)

    def _assert_chapter_digest(self, translation, book, chapter, actual_result):
        digest = hashlib.sha256(actual_result.encode('utf-8')).hexdigest()
        digests = _copyrighted_chapter_digests().get(translation)
        self.assertIsNotNone(digests, f'No chapter digests committed for {translation}')
        expected = digests.get(f'{book} {chapter}')
        self.assertIsNotNone(expected, f'No chapter digest committed for {translation} {book} {chapter}')
        self.assertEqual(expected, digest, f'Chapter digest is incorrect for {book} {chapter}')

    def test_sblgnt_does_not_publish_the_pericope(self):
        # SBLGNT is copyrighted, so the absent pericope is checked live and not stored as a fixture.
        bible = WebExtractor(translation='SBLGNT')
        with self.assertRaises(InvalidSearchError):
            bible.search('John 7:53')

    def test_translation_niv(self):
        translation = 'NIV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_nasb(self):
        translation = 'NASB'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_nkjv(self):
        translation = 'NKJV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_nrsv(self):
        translation = 'NRSV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_esv(self):
        translation = 'ESV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_web(self):
        translation = 'WEB'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_nlt(self):
        translation = 'NLT'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_kjv(self):
        translation = 'KJV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_asv(self):
        translation = 'ASV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_ylt(self):
        translation = 'YLT'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_net(self):
        translation = 'NET'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_nlv(self):
        translation = 'NLV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_kj21(self):
        translation = 'KJ21'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_akjv(self):
        translation = 'AKJV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_mev(self):
        translation = 'MEV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_leb(self):
        translation = 'LEB'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_brg(self):
        translation = 'BRG'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_ehv(self):
        translation = 'EHV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_esvuk(self):
        translation = 'ESVUK'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_gw(self):
        translation = 'GW'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_isv(self):
        translation = 'ISV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_jub(self):
        translation = 'JUB'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_nog(self):
        translation = 'NOG'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_nasb1995(self):
        translation = 'NASB1995'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_gnv(self):
        translation = 'GNV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_rva(self):
        translation = 'RVA'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_nivuk(self):
        translation = 'NIVUK'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_nrsvue(self):
        translation = 'NRSVUE'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_amp(self):
        translation = 'AMP'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_lsb(self):
        translation = 'LSB'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_csb(self):
        translation = 'CSB'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def test_translation_rsv(self):
        translation = 'RSV'
        self.check_baseline_passages(translation)
        self.check_omitted_passages(translation)

    def _check_translation(self, translation, contains_ot=True, contains_nt=True):
        self.check_baseline_passages(translation, translation_contains_ot=contains_ot,
                                     translation_contains_nt=contains_nt)
        if contains_nt:
            self.check_omitted_passages(translation)

    def test_translation_ampc(self):
        self._check_translation('AMPC')

    def test_translation_ceb(self):
        self._check_translation('CEB')

    def test_translation_cev(self):
        self._check_translation('CEV')

    def test_translation_csba(self):
        self._check_translation('CSBA')

    def test_translation_darby(self):
        self._check_translation('DARBY')

    def test_translation_dlnt(self):
        self._check_translation('DLNT', contains_ot=False)

    def test_translation_dra(self):
        self._check_translation('DRA')

    def test_translation_easy(self):
        self._check_translation('EASY')

    def test_translation_erv(self):
        self._check_translation('ERV')

    def test_translation_exb(self):
        self._check_translation('EXB')

    def test_translation_gnt(self):
        self._check_translation('GNT')

    def test_translation_hcsb(self):
        self._check_translation('HCSB')

    def test_translation_hhh(self):
        self._check_translation('HHH', contains_ot=False)

    def test_translation_icb(self):
        self._check_translation('ICB')

    def test_translation_mounce(self):
        self._check_translation('MOUNCE', contains_ot=False)

    def test_translation_nabre(self):
        self._check_translation('NABRE')

    def test_translation_ncb(self):
        self._check_translation('NCB')

    def test_translation_ncv(self):
        self._check_translation('NCV')

    def test_translation_nirv(self):
        self._check_translation('NIRV')

    def test_translation_nrsva(self):
        self._check_translation('NRSVA')

    def test_translation_nrsvace(self):
        self._check_translation('NRSVACE')

    def test_translation_nrsvce(self):
        self._check_translation('NRSVCE')

    def test_translation_ntfe(self):
        self._check_translation('NTFE', contains_ot=False)

    def test_translation_ojb(self):
        self._check_translation('OJB')

    def test_translation_rgt(self):
        self._check_translation('RGT')

    def test_translation_rsvce(self):
        self._check_translation('RSVCE')

    def test_translation_sblgnt(self):
        self._check_translation('SBLGNT', contains_ot=False)

    def test_translation_thgnt(self):
        self._check_translation('THGNT', contains_ot=False)

    def test_translation_tlb(self):
        self._check_translation('TLB')

    def test_translation_tlv(self):
        self._check_translation('TLV')

    def test_translation_tr1550(self):
        self._check_translation('TR1550', contains_ot=False)

    def test_translation_tr1894(self):
        self._check_translation('TR1894', contains_ot=False)

    def test_translation_voice(self):
        self._check_translation('VOICE')

    def test_translation_we(self):
        self._check_translation('WE', contains_ot=False)

    def test_translation_whnu(self):
        self._check_translation('WHNU', contains_ot=False)

    def test_translation_wlc(self):
        self._check_translation('WLC', contains_nt=False)

    def test_translation_wyc(self):
        self._check_translation('WYC')

    def test_other_language_translations(self):
        # One subtest per edition whose book list is published in another language.
        # RVA keeps the test above. An edition without Nehemiah skips the Old Testament baselines.
        from meaningless.utilities.language_catalogues import OTHER_LANGUAGE_EDITIONS
        for code, _language, _slug, _key in OTHER_LANGUAGE_EDITIONS:
            if code == 'RVA':
                continue
            contains_ot = common.get_chapter_count('Nehemiah', code) > 0
            contains_nt = common.get_chapter_count('Matthew', code) > 0
            with self.subTest(translation=code):
                self._check_translation(code, contains_ot=contains_ot, contains_nt=contains_nt)


if __name__ == "__main__":
    unittest.main()
