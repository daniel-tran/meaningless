import os
from meaningless.bible_base_downloader import BaseDownloader
from meaningless.utilities import json_file_interface


class JSONDownloader(BaseDownloader):
    """
    An downloader object that stores Bible passages into a local JSON file
    """

    def __init__(self, translation='NIV', show_passage_numbers=True, default_directory=os.getcwd(),
                 strip_excess_whitespace=False, enable_multiprocessing=True, use_ascii_punctuation=False,
                 capitalise_small_caps=False, get_raw_output=False, show_inline_notes=False,
                 show_commentary_asides=False, show_inline_headings=False, show_italics=False):
        super().__init__(json_file_interface.write, translation, show_passage_numbers, default_directory,
                         strip_excess_whitespace, enable_multiprocessing, use_ascii_punctuation,
                         file_extension='.json', write_key_as_string=False, capitalise_small_caps=capitalise_small_caps,
                         get_raw_output=get_raw_output, show_inline_notes=show_inline_notes,
                         show_commentary_asides=show_commentary_asides, show_inline_headings=show_inline_headings,
                         show_italics=show_italics)
