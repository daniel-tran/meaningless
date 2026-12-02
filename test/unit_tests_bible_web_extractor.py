import unittest
import sys
sys.path.append('../')
from meaningless import WebExtractor, InvalidSearchError, UnsupportedTranslationError


class UnitTests(unittest.TestCase):

    # Note: Tests will only be run if they are prefixed with test_ in their method name.
    #       All other methods will simply be interpreted as test helper functions.

    def test_get_passage(self):
        bible = WebExtractor()
        text = bible.search('Ecclesiastes 1:17')
        self.assertEqual('¹⁷ Then I applied myself to the understanding of wisdom, and also of '
                         'madness and folly, but I learned that this, too, is a chasing after the wind.', text,
                         'Passage is incorrect')

    def test_get_passage_empty(self):
        bible = WebExtractor()
        self.assertRaises(InvalidSearchError, bible.search, '')

    def test_get_passage_invalid(self):
        bible = WebExtractor()
        self.assertRaises(InvalidSearchError, bible.search, 'Barnabas 7')

    def test_get_passage_in_table_form(self):
        bible = WebExtractor()
        text = bible.search('Nehemiah 7:30 - 31')
        self.assertEqual('³⁰ of Ramah and Geba 621 ³¹ of Mikmash 122', text,
                         'Passage is incorrect')

    def test_get_passage_with_footnotes(self):
        bible = WebExtractor()
        text = bible.search('Nehemiah 7:71')
        # Footnotes are to be ignored
        self.assertEqual('⁷¹ Some of the heads of the families gave to the treasury '
                         'for the work 20,000 darics of gold and 2,200 minas of silver.', text,
                         'Passage is incorrect')

    def test_get_passage_with_italics_and_unicode_quotation_marks(self):
        bible = WebExtractor()
        text = bible.search('Matthew 27:46')
        # Preserve Unicode quotation marks, and don't bother trying to carry over the italics styling.
        self.assertEqual('⁴⁶ About three in the afternoon Jesus cried out in a loud voice, '
                         '“Eli, Eli, lema sabachthani?” (which means “My God, my God, '
                         'why have you forsaken me?”).',
                         text, 'Passage is incorrect')

    def test_get_passage_with_headings(self):
        bible = WebExtractor()
        text = bible.search('Exodus 22:31-23:1')
        ex22 = '³¹ “You are to be my holy people. So do not eat the meat of an animal ' \
               'torn by wild beasts; throw it to the dogs. '
        ex23 = '“Do not spread false reports. Do not help a guilty person by being a malicious witness.'
        # Use a multi-line string to account for the chapter transition
        self.assertEqual(f'''{ex22}\n\n{ex23}''', text, 'Passage is incorrect')

    def test_get_passage_with_subheadings(self):
        bible = WebExtractor()
        text = bible.search('Ezekiel 40:19-20')
        ez40_19 = '¹⁹ Then he measured the distance from the inside of the lower gateway to ' \
                  'the outside of the inner court; it was a hundred cubits on the east side as well as on the north. '
        ez40_20 = '²⁰ Then he measured the length and width of the north gate, ' \
                  'leading into the outer court.'
        # Ignore the subheading, but start its paragraph contents on a new line
        self.assertEqual(f'''{ez40_19}\n{ez40_20}''', text, 'Passage is incorrect')

    def test_get_passage_with_indentations(self):
        bible = WebExtractor()
        text = bible.search('Ecclesiastes 1:3')
        ecc1_3 = ['³ What do people gain from all their labors',
                  '    at which they toil under the sun?'
                  ]
        # Preserve leading spaces in the second line of the passage
        self.assertEqual('\n'.join(ecc1_3), text, 'Passage is incorrect')

    def test_get_passage_with_extended_dash(self):
        bible = WebExtractor()
        text = bible.search('Psalms 42:6')
        psalm_6 = ['⁶ My soul is downcast within me;',
                   '    therefore I will remember you',
                   'from the land of the Jordan,',
                   '    the heights of Hermon—from Mount Mizar.'
                   ]
        # The extended dash is a Unicode character, and should be preserved
        self.assertEqual('\n'.join(psalm_6), text, 'Passage is incorrect')

    def test_get_passage_with_spaced_out_passage_details(self):
        bible = WebExtractor()
        text = bible.search('  Titus                       2                 :                     1  ')
        titus2_1 = 'You, however, must teach what is appropriate to sound doctrine.'
        # The Bible Gateway search engine currently removes superfluous spaces in the passage string
        self.assertEqual(titus2_1, text, 'Passage is incorrect')

    def test_get_passage_with_dual_unicode_quotation_marks(self):
        bible = WebExtractor()
        text = bible.search('Leviticus 15:12')
        lev15_12 = '¹² “‘A clay pot that the man touches must be broken,' \
                   ' and any wooden article is to be rinsed with water.'
        # Preserve both sets of Unicode quotation marks
        self.assertEqual(lev15_12, text, 'Passage is incorrect')

    def test_get_passage_with_poetry_indentation(self):
        bible = WebExtractor()
        text = bible.search('Deuteronomy 7:10')
        deut7_10 = ['¹⁰ But',
                    'those who hate him he will repay to their face by destruction;',
                    '    he will not be slow to repay to their face those who hate him.']
        # In some cases, passage sections are nested within another <div> tag, presumably to apply CSS indentation
        self.assertEqual('\n'.join(deut7_10), text, 'Passage is incorrect')

    def test_get_passage_with_max_passage_limitation(self):
        bible = WebExtractor()
        text = bible.search('Genesis 1:1 - 40:38')
        gen10_15 = ['¹⁵ Canaan was the father of',
                    'Sidon his firstborn, and of the Hittites,']
        # The Bible Gateway search engine has a certain limit on the number of passages that can be requested at once.
        # Not much is currently known about this limitation, but users should be aware of this during use.
        # In this particular case, the last verse to return should be Genesis 10:15
        self.assertTrue(text.endswith('\n'.join(gen10_15)), 'Passage is incorrect')

    def test_get_empty_passage(self):
        bible = WebExtractor()
        text = bible.search('Luke 17:36')
        luke17_36 = '³⁶'
        # In rare cases, the passage can be empty/non-existent depending on the particular translation used.
        # For NIV, this passage is left empty, but ESV outright omits the passage.
        self.assertEqual(luke17_36, text, 'Passage is incorrect')

    def test_get_empty_passage_midway(self):
        bible = WebExtractor()
        text = bible.search('Luke 23:16 - 18')
        luke17 = ['¹⁶ Therefore, I will punish him and then release him.” ¹⁷ ',
                  '¹⁸ But the whole crowd shouted, “Away with this man! Release Barabbas to us!”'
                  ]
        # An empty passage in the middle of two other passages preserves its spaces
        self.assertEqual('\n'.join(luke17), text, 'Passage is incorrect')

    def test_get_passage_without_passage_numbers(self):
        bible = WebExtractor(show_passage_numbers=False)
        text = bible.search('2 John 1:2')
        john = 'because of the truth, which lives in us and will be with us forever:'
        self.assertEqual(john, text, 'Passage is incorrect')

    def test_get_empty_passage_without_passage_numbers(self):
        bible = WebExtractor(show_passage_numbers=False)
        text = bible.search('Luke 17:36')
        luke17_36 = ''
        # Without the passage number, the resulting passage text is empty even though the passage is "valid"
        self.assertEqual(luke17_36, text, 'Passage is incorrect')

    def test_get_passage_unsupported_translation(self):
        bible = WebExtractor(translation='msg')
        self.assertRaises(UnsupportedTranslationError, bible.search, 'Song of Songs 1:4')

    def test_get_passage_nlt(self):
        bible = WebExtractor(translation='NLT')
        text = bible.search('Ecclesiastes 1:17')
        eccl1_17 = '¹⁷ So I set out to learn everything from wisdom to madness and folly. ' \
                   'But I learned firsthand that pursuing all this is like chasing the wind.'
        self.assertEqual(eccl1_17, text, 'Passage is incorrect')

    def test_get_passage_nlt_interlude(self):
        bible = WebExtractor(translation='NLT')
        text = bible.search('Psalm 32:4')
        psalm32_4 = ['⁴ Day and night your hand of discipline was heavy on me.',
                     '    My strength evaporated like water in the summer heat. Interlude']
        # Explicit interludes should be omitted, and usually show as italicised text in the Psalm.
        # Implicit interludes are embedded within the passage itself, so not much can be done about it (e.g. YLT)
        self.assertEqual('\n'.join(psalm32_4), text, 'Passage is incorrect')

    def test_get_passage_esv_translation_note(self):
        bible = WebExtractor(translation='ESV')
        text = bible.search('John 7:53')
        john7_53 = '⁵³ They went each to his own house,'
        # Translation notes can vary between translations in both content and tag representation.
        # This could be problematic depending on how many form variations are present on the Bible Gateway site.
        self.assertEqual(john7_53, text, 'Passage is incorrect')

    def test_get_passage_net_double_square_brackets_with_trailing_space(self):
        bible = WebExtractor(translation='NET')
        text = bible.search('John 7:53')
        john7_53 = '⁵³ And each one departed to his own house.'
        # After removing the double square brackets, the double space should also be normalised correctly
        self.assertEqual(john7_53, text, 'Passage is incorrect')

    def test_get_passage_lowercase_translation(self):
        bible = WebExtractor(translation='NLT')
        passage = 'Ecclesiastes 1:17'
        text1 = bible.search(passage)
        bible.translation = 'nlt'
        text2 = bible.search(passage)
        # Translations should be case insensitive under the hood
        self.assertEqual(text1, text2, 'Passages do not match')

    def test_get_passage_nasb_asterisk(self):
        bible = WebExtractor(translation='NASB')
        text = bible.search('John 5:8')
        john5_8 = '⁸ Jesus said to him, “Get up, pick up your pallet and walk.”'
        # An asterisk is normally present within this passage using this translation, but it should be omitted.
        self.assertEqual(john5_8, text, 'Passage is incorrect')

    def test_get_passage_gw_unicode_marker(self):
        bible = WebExtractor(translation='GW')
        text = bible.search('Mark 16:20')
        mark16_20 = '²⁰ The disciples spread the Good News everywhere. The Lord worked with them. ' \
                    'He confirmed his word by the miraculous signs that accompanied it.'
        # Corner Unicode characters should be removed
        self.assertEqual(mark16_20, text, 'Passage is incorrect')

    def test_get_passage_jub_pilcrow(self):
        bible = WebExtractor(translation='JUB')
        text = bible.search('Acts 5:12')
        acts5_12 = '¹² And by the hands of the apostles many signs and wonders were wrought in the people. ' \
                   '(And they were all with one accord in Solomon’s porch.'
        # The pilcrow character and its trailing space should not be present
        self.assertEqual(acts5_12, text, 'Passage is incorrect')

    def test_get_passage_nrsv_double_spaces(self):
        bible = WebExtractor(translation='NRSV')
        text = bible.search('Matthew 1:2 - 3')
        matt = '² Abraham was the father of Isaac, and Isaac the father of Jacob, ' \
               'and Jacob the father of Judah and his brothers, ' \
               '³ and Judah the father of Perez and Zerah by Tamar, and Perez the father of Hezron, ' \
               'and Hezron the father of Aram,'
        # Trailing double space at the end of verse 2 should just shorten to a single space
        self.assertEqual(matt, text, 'Passage is incorrect')

    def test_get_passage_nrsvue_versenum_tag(self):
        bible = WebExtractor(translation='NRSVUE')
        text = bible.search('Matthew 9:1')
        matt = '¹ And after getting into a boat he crossed the sea and came to his own town.'
        # Passage already includes a superscript passage number, so no need to do special processing of versenum tags
        self.assertEqual(matt, text, 'Passage is incorrect')

    def test_get_passage_web_inline_reference(self):
        bible = WebExtractor(translation='WEB')
        text = bible.search('Mark 9:44')
        mark9_44 = '⁴⁴ ‘where their worm doesn’t die, and the fire is not quenched.’'
        # This passage has an in-line reference which is actually an anchor tag
        self.assertEqual(mark9_44, text, 'Passage is incorrect')

    def test_get_passage_web_multiple_inline_references(self):
        bible = WebExtractor(translation='WEB')
        text = bible.search('Mark 13:25')
        mark13_25 = '²⁵ the stars will be falling from the sky, ' \
                    'and the powers that are in the heavens will be shaken.'
        # Multiple in-line references are separated by a semi-solon, which should also be omitted
        self.assertEqual(mark13_25, text, 'Passage is incorrect')

    def test_get_passage_nkjv_interlude(self):
        bible = WebExtractor(translation='NKJV')
        text = bible.search('Psalm 32:4')
        psalm32_4 = ['⁴ For day and night Your hand was heavy upon me;',
                     'My vitality was turned into the drought of summer. Selah']
        # Explicit interludes should be omitted, and usually show as italicised text in the Psalm.
        self.assertEqual('\n'.join(psalm32_4), text, 'Passage is incorrect')

    def test_get_passage_with_ascii_punctuation(self):
        bible = WebExtractor(use_ascii_punctuation=True)
        text = bible.search('Leviticus 15:12')
        lev15_12 = '¹² "\'A clay pot that the man touches must be broken,' \
                   ' and any wooden article is to be rinsed with water.'
        self.assertEqual(lev15_12, text, 'Passage is incorrect')

    def test_get_passage_gnv_chapter_start(self):
        bible = WebExtractor(translation='GNV')
        text = bible.search('Jonah 1:1')
        jonah1_1 = '¹ The word of the Lord came also unto Jonah the son of Amittai, saying,'
        # The start of the chapter has a heading and a blurb of notable details within the chapter.
        # Both of which can be omitted, as they are mostly present for reference purposes.
        self.assertEqual(jonah1_1, text, 'Passage is incorrect')

    def test_get_passage_rva_english_and_spanish_search(self):
        bible = WebExtractor(translation='RVA')
        text1 = bible.search('Filipenses 1:22')
        text2 = bible.search('Philippians 1:22')
        # A feature of the Bible gateway search is that book names are internally standardised,
        # so this would also work for English translations using Spanish book names.
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_passage_rva_english_alternative_interfaces(self):
        bible = WebExtractor(translation='RVA')
        # The alternative interfaces enforce language-specific book names
        self.assertRaises(InvalidSearchError, bible.get_passage, 'Ecclesiastes', 1, 2)
        self.assertRaises(InvalidSearchError, bible.get_passages, 'Ecclesiastes', 1, 2, 3)
        self.assertRaises(InvalidSearchError, bible.get_chapter, 'Ecclesiastes', 1)
        self.assertRaises(InvalidSearchError, bible.get_chapters, 'Ecclesiastes', 1, 2)
        self.assertRaises(InvalidSearchError, bible.get_book, 'Ecclesiastes')
        self.assertRaises(InvalidSearchError, bible.get_passage_range, 'Ecclesiastes', 1, 2, 1, 3)

    def test_get_passage_nivuk_versenum_tags(self):
        bible = WebExtractor(translation='NIVUK')
        text = bible.search('Mark 15:27 - 29')
        mark = '²⁷ They crucified two rebels with him, one on his right and one on his left. ' \
               '²⁸ ' \
               '²⁹ Those who passed by hurled insults at him, shaking their heads and saying, ' \
               '‘So! You who are going to destroy the temple and build it in three days,'
        # Versenum tags normally have nothing of interest in their tag text, but they still have passage number
        # information that can be extracted instead
        self.assertEqual(mark, text, 'Passage is incorrect')

    def test_get_individual_passages_nivuk_versenum_tags(self):
        bible = WebExtractor(translation='NIVUK')
        text = [bible.search('John 5:4'), bible.search('Mark 9:44'), bible.search('Mark 15:28')]
        # If searching only for an omitted passage, the Web Extractor should not leak out passage separators
        self.assertEqual('⁴ ⁴⁴ ²⁸', ' '.join(text), 'Passage is incorrect')

    def test_get_passage_amp_erroneous_newline_in_versenum(self):
        bible = WebExtractor(translation='AMP')
        text = bible.search('Psalm 67:2')
        psalm = '² That Your way may be known on earth,\nYour salvation and deliverance among all nations.'
        # The AMP translation has some passages where a newline follows after the verse number,
        # which is removed in order to preserve consistency with other translations
        self.assertEqual(psalm, text, 'Passage is incorrect')

    def test_get_passage_amp_erroneous_newline_in_versenum_without_passage_numbers(self):
        bible = WebExtractor(translation='AMP', show_passage_numbers=False)
        text = bible.search('Psalm 67:2')
        psalm = 'That Your way may be known on earth,\nYour salvation and deliverance among all nations.'
        # The newline that follows after the omitted verse number should still be removed
        self.assertEqual(psalm, text, 'Passage is incorrect')

    def test_get_passages_with_bracket_preceding_superscript_number_without_passage_numbers(self):
        bible = WebExtractor(translation='CSB', show_passage_numbers=False)
        text = bible.search('John 7:52-53')
        # Ensure the bracket not accidentally removed with the passage number
        self.assertEqual('“You aren’t from Galilee too, are you?” they replied. '
                         '“Investigate and you will see that no prophet arises from Galilee.” \n'
                         '[Then each one went to his house.', text, 'Passage is incorrect')

    def test_get_passages_with_small_caps(self):
        bible = WebExtractor(capitalise_small_caps=True)
        text = bible.search('Isaiah 42:5')
        isaiah = ['⁵ This is what God the LORD says—',
                  'the Creator of the heavens, who stretches them out,',
                  '    who spreads out the earth with all that springs from it,',
                  '    who gives breath to its people,',
                  '    and life to those who walk on it:']
        self.assertEqual('\n'.join(isaiah), text, 'Passage is incorrect')

    # -------------- Tests for the alternative interfaces --------------
    # Given the precondition that directly querying the Bible Gateway site has been tested extensively,
    # these tests are only concerned with ensuring method consistency with the same data.

    @staticmethod
    def get_alternative_interface_options():
        return [{'translation': 'NIV', 'show_passage_numbers': True},
                {'translation': 'NLT', 'show_passage_numbers': True},
                {'translation': 'NIV', 'show_passage_numbers': False},
                {'translation': 'NIV', 'show_passage_numbers': True},
                ]

    def test_get_online_passage(self):
        bible = WebExtractor()
        options = self.get_alternative_interface_options()
        for option in options:
            bible.translation = option['translation']
            bible.show_passage_numbers = option['show_passage_numbers']

            text1 = bible.search('Ecclesiastes 1:17')
            text2 = bible.get_passage('Ecclesiastes', 1, 17)
            self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_passages(self):
        bible = WebExtractor()
        options = self.get_alternative_interface_options()
        for option in options:
            bible.translation = option['translation']
            bible.show_passage_numbers = option['show_passage_numbers']

            text1 = bible.search('Ezekiel 40:19-20')
            text2 = bible.get_passages('Ezekiel', 40, 19, 20)
            self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_chapter(self):
        bible = WebExtractor()
        options = self.get_alternative_interface_options()
        for option in options:
            bible.translation = option['translation']
            bible.show_passage_numbers = option['show_passage_numbers']

            text1 = bible.search('Daniel 5')
            text2 = bible.get_chapter('Daniel', 5)
            self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_chapters(self):
        bible = WebExtractor()
        options = self.get_alternative_interface_options()
        for option in options:
            bible.translation = option['translation']
            bible.show_passage_numbers = option['show_passage_numbers']

            text1 = bible.get_chapter('Amos', 8) + '\n' + bible.get_chapter('Amos', 9)
            text2 = bible.get_chapters('Amos', 8, 9)
            # Chapters interface should be the same as requesting the individual chapters with newline separators
            self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_passage_range(self):
        bible = WebExtractor()
        options = self.get_alternative_interface_options()
        for option in options:
            bible.translation = option['translation']
            bible.show_passage_numbers = option['show_passage_numbers']

            text1 = bible.get_passage('Amos', 8, 14) + '\n' + bible.get_passage('Amos', 9, 1)
            text2 = bible.get_passage_range('Amos', 8, 14, 9, 1)
            # A passage range should be the same as putting all the passage together with newline separators
            self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_book(self):
        bible = WebExtractor()
        options = self.get_alternative_interface_options()
        for option in options:
            bible.translation = option['translation']
            bible.show_passage_numbers = option['show_passage_numbers']

            text1 = bible.get_chapters('2 Thessalonians', 1, 3)
            text2 = bible.get_book('2 Thessalonians')
            # A book should be the same ass getting all the chapters in a given book
            self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_passage_range_with_intermediate_chapters(self):
        bible = WebExtractor()
        text1 = bible.get_passage('Daniel', 3, 30) + '\n' + \
            bible.get_chapter('Daniel', 4) + '\n' + \
            bible.get_passage('Daniel', 5, 1)
        text2 = bible.get_passage_range('Daniel', 3, 30, 5, 1)
        # A passage range with intermediate chapters should be the same as manually putting all the passages together
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_passage_range_from_same_chapter(self):
        bible = WebExtractor()
        text1 = bible.get_passages('Ezekiel', 40, 19, 20)
        # A passage range in the same chapter should be the same as calling the passages extraction method
        text2 = bible.get_passage_range('Ezekiel', 40, 19, 40, 20)
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_passage_with_excessive_values(self):
        bible = WebExtractor()
        text1 = bible.search('Ecclesiastes 1:1')
        text2 = bible.get_passage('Ecclesiastes', -1, -1)
        self.assertEqual(text1, text2, 'Passage is incorrect')
        # Starting passage is not valid
        self.assertRaises(InvalidSearchError, bible.get_passage, 'Ecclesiastes', 10000, 10000)

    def test_get_online_passages_with_excessive_values(self):
        bible = WebExtractor()
        text1 = bible.search('Ecclesiastes 1:1')
        text2 = bible.get_passages('Ecclesiastes', -1, -1, -1)
        self.assertEqual(text1, text2, 'Passage is incorrect')
        # Starting passage is not valid
        self.assertRaises(InvalidSearchError, bible.get_passages, 'Ecclesiastes', 10000, 10000, 10000)
        # Starting passage is valid again
        text1 = bible.search('Ecclesiastes 12')
        text2 = bible.get_passages('Ecclesiastes', 10000, 1, 10000)
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_chapter_with_excessive_values(self):
        bible = WebExtractor()
        text1 = bible.search('Ecclesiastes 1')
        text2 = bible.get_chapter('Ecclesiastes', -1)
        self.assertEqual(text1, text2, 'Passage is incorrect')
        # This should scale down to the last chapter number of the book
        text1 = bible.search('Ecclesiastes 12')
        text2 = bible.get_chapter('Ecclesiastes', 10000)
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_chapters_with_excessive_values(self):
        bible = WebExtractor()
        text1 = bible.search('Ecclesiastes 1')
        text2 = bible.get_chapters('Ecclesiastes', -1, -1)
        self.assertEqual(text1, text2, 'Passage is incorrect')
        # This should scale down to the last chapter number of the book
        text1 = bible.search('Ecclesiastes 12')
        text2 = bible.get_chapters('Ecclesiastes', 10000, 10000)
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_passage_range_with_excessive_values(self):
        bible = WebExtractor()
        text1 = bible.search('Ecclesiastes 1:1')
        text2 = bible.get_passage_range('Ecclesiastes', -1, -1, -1, -1)
        self.assertEqual(text1, text2, 'Passage is incorrect')
        # Starting passage is not valid
        self.assertRaises(InvalidSearchError, bible.get_passage_range, 'Ecclesiastes', 10000, 10000, 10000, 10000)
        # Starting passage is valid again
        text1 = bible.search('Ecclesiastes 12')
        text2 = bible.get_passage_range('Ecclesiastes', 10000, -1, 10000, 10000)
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_get_online_passage_range_with_values_over_100(self):
        bible = WebExtractor(translation='NASB1995')
        # All chapter and passage parameters are over 100 and are still valid, so check that these are not being capped
        text1 = ['¹⁰¹ I have restrained my feet from every evil way,',
                 'That I may keep Your word.',
                 '¹⁰² I have not turned aside from Your ordinances,',
                 'For You Yourself have taught me.',
                 '¹⁰³ How sweet are Your words to my taste!',
                 'Yes, sweeter than honey to my mouth!']
        text2 = bible.get_passage_range("Psalms", 119, 101, 119, 103)
        self.assertEqual('\n'.join(text1), text2, 'Passage is incorrect')

    # -------------- Tests for multiple passage searching --------------

    def test_search_multiple(self):
        bible = WebExtractor()
        text1 = bible.search('Ecclesiastes 1:17') + '\n' + bible.search('Philemon 1:1')
        text2 = bible.search_multiple(['Ecclesiastes 1:17', 'Philemon 1:1'])
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_search_multiple_single_passage(self):
        bible = WebExtractor()
        text1 = bible.search('Ecclesiastes 1:17')
        text2 = bible.search_multiple(['Ecclesiastes 1:17'])
        # Searching multiple passages with a one-item list should be the same as invoking the search method
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_search_multiple_empty(self):
        bible = WebExtractor()
        self.assertRaises(InvalidSearchError, bible.search_multiple, [])

    def test_search_multiple_duplicate_entries(self):
        bible = WebExtractor()
        expected_passage = bible.search('Ecclesiastes 1:17')
        text1 = '\n'.join([expected_passage, expected_passage])
        text2 = bible.search_multiple(['Ecclesiastes 1:17', 'Ecclesiastes 1:17'])
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_search_multiple_single_invalid_passage(self):
        bible = WebExtractor()
        text1 = bible.search('Ecclesiastes 1:17')
        text2 = bible.search_multiple(['Ecclesiastes 1:17', 'Barnabas 7'])
        # An invalid passage in a multiple passage search is ignored
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_search_multiple_all_invalid_passages(self):
        bible = WebExtractor()
        self.assertRaises(InvalidSearchError, bible.search_multiple, ['Barnabas 7', 'Barnabas 8'])

    def test_search_multiple_manual_delimiter(self):
        bible = WebExtractor()
        text1 = '\n'.join([bible.search('Ecclesiastes 1:17'), bible.search('Philemon 1:1')])
        text2 = bible.search_multiple(['Ecclesiastes 1:17;Philemon 1:1', ''])
        # While unconventional, this still resolves to a valid search URL
        self.assertEqual(text1, text2, 'Passage is incorrect')

    def test_show_italics_marks_words_added_for_clarity(self):
        # NKJV italics are words supplied for clarity. They stay plain text unless the flag is set.
        plain = WebExtractor(translation='NKJV').search('Genesis 1:10')
        marked = WebExtractor(translation='NKJV', show_italics=True).search('Genesis 1:10')
        self.assertIn('dry land Earth', plain)
        self.assertIn('it was', plain)
        self.assertIn('dry 𝑙𝑎𝑛𝑑 Earth', marked)
        self.assertIn('𝑖𝑡 𝑤𝑎𝑠', marked)
        self.assertNotIn('land', marked)
        # Punctuation and a verse number inside an italic span stay upright. Only the letters change.
        cry = WebExtractor(translation='NIV', show_italics=True).search('Matthew 27:46')
        self.assertIn('“𝐸𝑙𝑖, 𝐸𝑙𝑖,', cry)
        self.assertIn('𝑠𝑎𝑏𝑎𝑐ℎ𝑡ℎ𝑎𝑛𝑖?”', cry)
        pericope = WebExtractor(translation='NIV', show_italics=True).search('John 8:6')
        self.assertTrue(pericope.startswith('⁶ '), pericope)
        self.assertIn('𝑇ℎ𝑒𝑦 𝑤𝑒𝑟𝑒 𝑢𝑠𝑖𝑛𝑔 𝑡ℎ𝑖𝑠 𝑞𝑢𝑒𝑠𝑡𝑖𝑜𝑛 𝑎𝑠 𝑎 𝑡𝑟𝑎𝑝,', pericope)

    def test_added_translations_extract_cleanly(self):
        # One short passage per newly supported edition. The snippets are only long enough to show that
        # the verse text survived and that notes, headings and footers did not.
        samples = {
            'AMPC': ('John 1:1', 'In the beginning [before all time] was the Word'),
            'CEB': ('John 1:1', 'In the beginning was the Word'),
            'CEV': ('John 1:1', 'who is called the Word'),
            'CSBA': ('John 1:1', 'the Word was with God'),
            'DARBY': ('John 1:1', 'In [the] beginning was the Word'),
            'DLNT': ('John 1:1', 'In the beginning was the Word'),
            'DRA': ('John 1:1', 'In the beginning was the Word'),
            'EASY': ('John 1:1', 'the Word was already there'),
            'ERV': ('John 1:1', 'Before the world began, the Word was there'),
            'GNT': ('John 1:1', 'the Word already existed'),
            'HCSB': ('John 1:1', 'the Word was with God'),
            'ICB': ('John 1:1', 'Before the world began, there was the Word'),
            'NCB': ('John 1:1', 'In the beginning was the Word'),
            'NCV': ('John 1:1', 'In the beginning there was the Word'),
            'NIRV': ('John 1:1', 'the Word was already there'),
            'NRSVA': ('John 1:1', 'In the beginning was the Word'),
            'NRSVACE': ('John 1:1', 'In the beginning was the Word'),
            'NRSVCE': ('John 1:1', 'In the beginning was the Word'),
            'NTFE': ('John 1:1', 'The Word was close beside God'),
            'RGT': ('John 1:1', 'In the beginning was the Word'),
            'RSVCE': ('John 1:1', 'In the beginning was the Word'),
            'TLB': ('John 1:1', '¹-² Before anything else existed, there was Christ'),
            'TLV': ('John 1:1', 'In the beginning was the Word'),
            'WE': ('John 1:1', 'The Word already was'),
            'WYC': ('John 1:1', 'In the beginning was the word'),
        }
        banned = ('Footnotes', 'Cross references', 'Read full chapter', '<a ', '<sup')
        for translation, (passage, snippet) in samples.items():
            text = WebExtractor(translation=translation).search(passage)
            self.assertTrue(text.strip(), translation)
            self.assertIn(snippet, text, translation)
            for marker in banned:
                self.assertNotIn(marker, text, f'{translation} leaked {marker}')

    def test_original_language_and_special_layouts(self):
        wlc = 'בְּרֵאשִׁ֖ית בָּרָ֣א אֱלֹהִ֑ים אֵ֥ת הַשָּׁמַ֖יִם וְאֵ֥ת הָאָֽרֶץ׃'
        sblgnt = 'Ἐν ἀρχῇ ἦν ὁ λόγος, καὶ ὁ λόγος ἦν πρὸς τὸν θεόν, καὶ θεὸς ἦν ὁ λόγος.'
        stephanus = 'εν αρχη ην ο λογος και ο λογος ην προς τον θεον και θεος ην ο λογος'
        # Logical Hebrew order is preserved (the verse still begins with bet), including niqqud.
        self.assertEqual(wlc, WebExtractor(translation='WLC').get_passage('Genesis', 1, 1))
        self.assertEqual(wlc, WebExtractor(translation='WLC').get_passage('בראשית', 1, 1))
        # A verse that is not verse 1 keeps a superscript number, and the qere/ketiv marks stay.
        wlc_joel = WebExtractor(translation='WLC').search('Joel 4:1')
        self.assertTrue(wlc_joel.startswith('כִּ֗י'), wlc_joel)
        self.assertIn('׳אָשׁוּב׳', wlc_joel)
        self.assertIn('״אָשִׁ֛יב״', wlc_joel)
        ranged = WebExtractor(translation='WLC').search('Genesis 1:1-3')
        self.assertIn('² ', ranged)
        self.assertIn('³ ', ranged)

        self.assertEqual(sblgnt, WebExtractor(translation='SBLGNT').get_passage('John', 1, 1))
        self.assertEqual(sblgnt, WebExtractor(translation='SBLGNT').get_passage('Κατα Ιωαννην', 1, 1))
        self.assertEqual(sblgnt, WebExtractor(translation='THGNT').get_passage('John', 1, 1))
        self.assertEqual(stephanus, WebExtractor(translation='TR1550').search('John 1:1'))
        self.assertEqual(stephanus, WebExtractor(translation='TR1894').search('John 1:1'))
        self.assertEqual(stephanus, WebExtractor(translation='WHNU').search('John 1:1'))

        # The Hebrew New Testament uses Bible Gateway's published (sometimes abbreviated) book names.
        hhh = WebExtractor(translation='HHH')
        hebrew_john = 'בראשית היה הדבר, והדבר היה עם האלוהים, ואלוהים היה הדבר.'
        self.assertEqual(hebrew_john, hhh.get_passage('John', 1, 1))
        self.assertEqual(hebrew_john, hhh.get_passage('הבשורה על-פי יוחנן', 1, 1))
        self.assertNotIn('א ', hebrew_john)

        # Reverse interlinear keeps the English surface and the transliterated lemma distinct.
        mounce = WebExtractor(translation='MOUNCE').search('John 1:1')
        self.assertIn('In (en) the beginning (archē)', mounce)
        self.assertIn('Word (logos)', mounce)
        self.assertNotIn('In en the', mounce)

        # Expanded Bible notes are dropped, including the space they left before punctuation.
        exb = WebExtractor(translation='EXB').search('Ecclesiastes 1:2')
        self.assertIn('·Useless!', exb)
        self.assertNotIn('Preacher', exb)
        self.assertNotIn('Absurd', exb)
        exb_with_notes = WebExtractor(translation='EXB', show_inline_notes=True).search('Ecclesiastes 1:2')
        self.assertIn('or Preacher', exb_with_notes)
        self.assertIn('Absurd', exb_with_notes)

        # The Voice's commentary aside is dropped; the scripted line is kept.
        voice = WebExtractor(translation='VOICE').search('John 1:1')
        self.assertIn('Before time itself was measured, the Voice was speaking.', voice)
        self.assertNotIn('This Gospel begins', voice)
        voice_with_aside = WebExtractor(translation='VOICE', show_commentary_asides=True).search('John 1:1')
        self.assertIn('This Gospel begins', voice_with_aside)
        self.assertIn('Before time itself was measured, the Voice was speaking.', voice_with_aside)

        # In-prose citations that the Orthodox Jewish Bible prints as part of the sentence are kept.
        ojb = WebExtractor(translation='OJB').get_passage('Yochanan', 1, 1)
        self.assertIn('YESHAYAH 55:11', ojb)
        self.assertIn('Dvar Hashem', ojb)
        self.assertNotIn('Footnotes', ojb)

        # Section headings and footnotes embedded beside the NABRE verse are not part of the text.
        nabre = WebExtractor(translation='NABRE').search('Genesis 1:1')
        self.assertIn('when God created the heavens and the earth', nabre)
        self.assertNotIn('Story of Creation', nabre)
        self.assertNotIn('Priestly', nabre)
        nabre_with_heading = WebExtractor(translation='NABRE', show_inline_headings=True).search('Genesis 1:1')
        self.assertIn('The Story of Creation.', nabre_with_heading)
        self.assertNotIn('Priestly', nabre_with_heading)

        # Deuterocanonical books are addressable when that edition publishes them.
        tobit = WebExtractor(translation='CEB').search('Tobit 1:1')
        self.assertTrue(tobit.startswith('This scroll is a story told by Tobit'))
        self.assertNotIn('Footnotes', tobit)

    def test_missing_testament_is_rejected(self):
        # Old-Testament-only and New-Testament-only editions fail the search instead of returning
        # another translation's text or an empty passage that looks successful.
        for translation, passage in (
                ('WLC', 'John 1:1'),
                ('SBLGNT', 'Genesis 1:1'),
                ('HHH', 'Genesis 1:1'),
                ('DLNT', 'Genesis 1:1'),
                ('MOUNCE', 'Genesis 1:1'),
                ('WE', 'Genesis 1:1')):
            bible = WebExtractor(translation=translation)
            self.assertRaises(InvalidSearchError, bible.search, passage)

    # -------------- Tests which are ignored due to being unsupported translations --------------

    # def test_get_passage_exb(self):
    #     text = bible_extractor.get_passage('Ecclesiastes 1:17', translation='EXB')
    #     eccl1_17 = '¹⁷ So I ·decided to find out about wisdom and knowledge and also ' \
    #                '·about foolish thinking, but this turned out to be like chasing the wind.'
    #     # The in-line notes should be removed along with any erroneous spaces
    #     self.assertEqual(eccl1_17, text, 'Passage is incorrect')

    # def test_get_passage_hcsb_interlude(self):
    #     text = bible_extractor.get_passage('Psalm 32:4', translation='HCSB')
    #     psalm32_4 = ['⁴ For day and night Your hand was heavy on me;',
    #                  'my strength was drained',
    #                  'as in the summer’s heat.']
    #     # Some translations such as HCSB use a dedicated <selah> tag for Psalm interludes, and is to be excluded
    #     # as it does not appear to be part of the actual Psalm lyrics.
    #     self.assertEqual('\n'.join(psalm32_4), text, 'Passage is incorrect')


if __name__ == "__main__":
    unittest.main()
