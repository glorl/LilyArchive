import argparse
import os,json, sqlite3
from pathlib import Path
import pandas as pd
from lilyfunctions import (
    filter_pieces,
    lilypond_include_directives,
    parse_lilypond_assignments,
    replace_pattern,
    voice_count,
    normalize_lilypond_identifier,
)
from lilypond_cleaner import clean_lilypond_sources
from itertools import chain
from dataclasses import dataclass

def parse_json_list(value):
    if pd.isna(value) or not str(value).strip():
        return []
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return [str(value)]
    return parsed if isinstance(parsed, list) else [parsed]

@dataclass
class piece:
    folder: str
    composer: str
    title: str
    subtitle: str
    voice: str
    part: str
    partnumber: int
    part_long: str
    padding: str
    basicdistance: str
    block: str

@dataclass
class bookpart:
    piecelist: list
    replacements_dict_lytex: dict
    path_lytex: str
    lytex_name_voice: str

    def generate(self):
        staffblock = ''
        # for iblock in [self.piece.block]:
        for ipiece in self.piecelist:
            block = ipiece.block
            staffblock = staffblock + f'           \\new Staff << '\
                +block\
                +f'  \n         >>\n'
        self.scoreline = f'    \\score{{ \n        \\layout{{ system-system-spacing = #\'((padding . '\
            +f'{self.piecelist[0].padding} ) (basic-distance . '\
            +f'{self.piecelist[0].basicdistance} )) }} \n'\
            +f'        \\new StaffGroup <<\n'\
            +staffblock+f'      >>\n    }}  \n'
        self.generate_markup()

    def generate_titleline(self):
        if self.piecelist[0].subtitle is not None:
            self.titleline   = f'            \\fill-line {{\\line{{\\abs-fontsize #18 {{ \\sans {{{self.piecelist[0].title }}} }} }} }}\n' \
                +f'            \\fill-line {{\\line{{\\abs-fontsize #16 {{ \\sans {{{self.piecelist[0].subtitle}}} }} }} }} '
        else: 
            self.titleline   = f"           \\fill-line {{\\line{{\\abs-fontsize #18 {{ \\sans {{{self.piecelist[0].title}}} }} }} }}"            
    def generate_partsline(self):
        if self.piecelist[0].part_long:
            self.partsline=f'           \\fill-line {{\\line{{\\abs-fontsize #14 {{ \\sans {{{self.piecelist[0].part_long}}} }} }} \\line {{}}}} \n'
    def generate_composerline(self):
        self.composerline= f'            \\fill-line {{\\line {{}} \\line{{\\abs-fontsize #12 {{ \\sans {{{self.piecelist[0].composer}}} }} }} }}'
    def generate_markup(self):
        if not self.piecelist[0].part_long:
            self.generate_titleline()
            self.generate_composerline()
            self.markupline = f'    \\markup{{\n        \\column{{ \n{self.titleline} \n{self.composerline} \n        }} \n    }}\n'
        else:
            if self.piecelist[0].partnumber==0:
                self.generate_titleline()
                self.generate_composerline()
                self.generate_partsline()
                self.markupline = '    \\markup{\n        \\column{ \n'+self.titleline+' \n'+self.composerline+' \n ' \
                    + self.partsline + '        }\n    }\n'
            else:
                self.generate_partsline()
                self.markupline = '    \\markup{\n        \\column{\n' \
                    +'           \\fill-line {\\line{\\abs-fontsize #30 { {\\null} } } } \n' \
                    +'           \\fill-line {\\line{\\abs-fontsize #30 { {\\null} } } } \n' \
                    +'           \\fill-line {\\line{\\abs-fontsize #30 { {\\null} } } } \n' \
                    + self.partsline + '}\n   }\n'

    def write_bookpart(self):
        ftemplate_bookpart  = open(os.path.join(path_templates,'bookpart.lytex'),"r")
        fcopy_bookpart      = open(os.path.join(self.path_lytex,self.piecelist[0].folder+'_'+self.lytex_name_voice+'_'+self.piecelist[0].part+'.lytex'),"wt")
        for line in ftemplate_bookpart:
            replacements_dict_lytex,pattern,line = replace_pattern(self.replacements_dict_lytex,line)
            fcopy_bookpart.write(line)
        fcopy_bookpart.close()
        ftemplate_bookpart.close()

@dataclass
class songsheet:
    piecelist: list
    replacements_dict_lytex: dict
    path_lytex: str
    lytex_name_voice: str
  
    def generate(self):
        # Kombiniere Melodie, Lyrics, Chords aus der DB
        self.melody_block = parse_lilypond_assignments(...)  # Noten laden
        self.lyrics = json.loads(self.piecelist[0].lyrics)
        self.chords = json.loads(self.piecelist[0].chords)
        self.additional_verses = "\n".join(json.loads(self.piece.additional_verses))
        # Ersetze Platzhalter in songsheet.lytex


def prepare_piece_list(conn, voicelist, foldernames, path_lilypond):
    my_piece_list = []
    for folder in foldernames:
        # filter dataframe instead of querying again
        df = pd.read_sql_query(f"SELECT * FROM pieces WHERE foldername = '{folder}'", conn)
        
        for voice in voicelist:
            # extract data from sqlite database
            title       = df.at[0,'title'] 
            subtitle    = df.at[0,'subtitle']
            composer    = df.at[0,'composer']
            parts       = df['parts'].apply(parse_json_list)[0]
            parts_long  = df['parts_long'].apply(parse_json_list)[0]
            
            path_lytex  = os.path.join(path_lilypond, folder)
            # extract json fields from sqlite database
            instrumentname= json.loads(df.at[0,'instrumentname'])[voice]
            padding       = json.loads(df.at[0,'padding'])[voice]
            basicdistance = json.loads(df.at[0,'basicdistance'])[voice]
            
            ly_sourcecode = parse_lilypond_assignments(path_lytex)
            for name, block in ly_sourcecode.items():
                parts_to_process = parts or [None]
                for partnumber, part in enumerate(parts_to_process):
                    if part is None:
                        part = name.removesuffix(voice)
                        part = normalize_lilypond_identifier(part)
                    if parts_long:
                        part_long = parts_long[partnumber]
                    else:
                        part_long = []
                    canonical_part = (
                        normalize_lilypond_identifier(part)
                        if part is not None
                        else ""
                    )
                    canonical_name = normalize_lilypond_identifier(name)
                    voice_position = canonical_name.casefold().find(
                        voice.casefold()
                    )
                    assignment_tail = (
                        canonical_name[
                            voice_position + len(voice):
                        ]
                        if voice_position >= 0
                        else canonical_name
                    )
                    if (
                        canonical_part
                        and (
                            canonical_part.casefold()
                            in canonical_name.casefold()
                            or canonical_part.casefold().endswith(
                                assignment_tail.casefold()
                            )
                            or assignment_tail.casefold().endswith(
                                canonical_part.casefold()
                            )
                        )
                        and voice.casefold() in canonical_name.casefold()
                    ):
                        my_piece = piece(
                            folder,
                            composer,
                            title,
                            subtitle,
                            voice,
                            canonical_part,
                            partnumber,
                            part_long,
                            padding,
                            basicdistance,
                            block,
                        )
                        my_piece_list.append(my_piece)
    return my_piece_list

def write_output(conn, my_piece_list, voicelist_full, foldernames, replacements_dict_lytex, path_lilypond, path_voices, path_templates):
    # write output (bookpart.lytex, book.lytex) for bookparts
    for voice in voicelist_full:
        replacements_dict_lytex['includes_lytex'] = ''
        length_voice, ivoicelist = voice_count(voice)
        if length_voice > 1:
            lytex_name_voice = 'Partitur'
        else:
            lytex_name_voice = voice

        for folder in foldernames:
            # filter dataframe instead of querying again
            df = pd.read_sql_query("SELECT * FROM pieces WHERE foldername = ?",conn,params=(folder,))        
            df_bookparts = df[df['piece_type'] == 'bookpart']
            df_songsheets = df[df['piece_type'] == 'songsheet']
            
            # Handle bookparts
            if not df_bookparts.empty:
                partlist = df_bookparts['parts'].apply(parse_json_list).iloc[0]
                if not partlist:
                    partlist = list(dict.fromkeys(
                        ipiece.part for ipiece in my_piece_list
                        if ipiece.folder == folder
                    ))
                else:
                    partlist = [
                        normalize_lilypond_identifier(part)
                        for part in partlist
                    ]
                if length_voice > 1:
                    instrumentname_adapted = 'Partitur'
                else:
                    instrumentname_adapted = json.loads(df_bookparts.iloc[0]['instrumentname'])[voice]

                for ipart in partlist:
                    filter_criteria = {'folder': folder, 'part': ipart, 'voice': ivoicelist}
                    my_piece_list_filtered3 = filter_pieces(my_piece_list, filter_criteria)

                    if my_piece_list_filtered3:
                        path_lytex = os.path.join(path_lilypond, folder)
                        ipiece = my_piece_list_filtered3[0]
                        includes_lytex = f'\\include "{os.path.join(path_lytex, ipiece.folder + "_" + lytex_name_voice + "_" + ipiece.part + ".lytex")}"\n'
                        replacements_dict_lytex['includes_lytex'] += f'        {includes_lytex}'

                        mybookpart = bookpart(my_piece_list_filtered3, replacements_dict_lytex, path_lytex, lytex_name_voice)
                        mybookpart.generate()

                        # markup (titleline, composerline, subtitle, ... )
                        replacements_dict_lytex['score_overall'] = mybookpart.markupline + mybookpart.scoreline
                        replacements_dict_lytex['emptyline'] = ''
                        replacements_dict_lytex['instrumentname'] = instrumentname_adapted
                        mybookpart.replacements_dict_lytex = replacements_dict_lytex

                        mybookpart.write_bookpart()

        # write book for bookparts
        if replacements_dict_lytex['includes_lytex']:
            ftemplate_book = open(os.path.join(path_templates, 'book.lytex'), "r")
            fcopy_book = open(os.path.join(path_voices, lytex_name_voice + '.lytex'), "wt")

            for line in ftemplate_book:
                replacements_dict_lytex, pattern, line = replace_pattern(replacements_dict_lytex, line)
                fcopy_book.write(line)

            ftemplate_book.close()
            fcopy_book.close()

    # Handle songsheets separately
    for folder in foldernames:
        df = pd.read_sql_query("SELECT * FROM pieces WHERE foldername = ?", conn, params=(folder,))
        df_songsheets = df[df['piece_type'] == 'songsheet']
        
        if not df_songsheets.empty:
            replacements_dict_lytex['includes_lytex'] = ''
            for index, row in df_songsheets.iterrows():
                # Assuming songsheets have their own lytex files or generate them here
                # For now, include the songsheet lytex if it exists
                path_lytex = os.path.join(path_lilypond, folder)
                songsheet_file = f"{folder}.lytex"  # Adjust based on your naming
                if os.path.exists(os.path.join(path_lytex, songsheet_file)):
                    includes_lytex = f'\\include "{os.path.join(path_lytex, songsheet_file)}"\n'
                    replacements_dict_lytex['includes_lytex'] += f'        {includes_lytex}'

            # write songbook
            if replacements_dict_lytex['includes_lytex']:
                ftemplate_songbook = open(os.path.join(path_templates, 'songbook.lytex'), "r")
                fcopy_songbook = open(os.path.join(path_voices, folder + '_songbook.lytex'), "wt")

                for line in ftemplate_songbook:
                    replacements_dict_lytex, pattern, line = replace_pattern(replacements_dict_lytex, line)
                    fcopy_songbook.write(line)

                ftemplate_songbook.close()
                fcopy_songbook.close()


########################################################
# read input from database
cwd = os.getcwd()
path_lilypond   = os.path.join(cwd,'+lilypond')
path_voices     = os.path.join(cwd,'+voices')
path_json       = os.path.join(cwd,'+voices')
path_includes   = os.path.join(cwd,'+includes')
path_templates  = os.path.join(cwd,'+templates')

argument_parser = argparse.ArgumentParser(description="Generate voice books from a JSON configuration.")
argument_parser.add_argument(
    "--input-json",
    required=True,
    help="JSON configuration file, either relative to the repository root or +voices/.",
)
args = argument_parser.parse_args()

input_json_path = args.input_json
if not os.path.isabs(input_json_path) and not os.path.dirname(input_json_path):
    input_json_path = os.path.join(path_json, input_json_path)
if not os.path.isfile(input_json_path):
    argument_parser.error(f"input JSON file not found: {args.input_json}")

replacements_dict_lytex = dict()
# dictionary to replace expressions in both lytex files (bookpart.lytex, book.lytex )
replacements_dict_lytex['pheight']     = "#280"
replacements_dict_lytex['pwidth']      = "#230"
replacements_dict_lytex['horizontalshift'] = "-15mm"
replacements_dict_lytex['printpagenumber'] = "##f"
replacements_dict_lytex['bookheader']      = ""
replacements_dict_lytex['includes_lyfiles'] = lilypond_include_directives(path_includes)

# open json (basic info)
with open(input_json_path, "r", encoding="utf-8") as finput:
    data = json.load(finput)

conn = sqlite3.connect("+voices/pieces.sqlite")


my_piece_list = []
voicelist_structured =data['Stuecke']['voices']

# prepare voicelist (flattened, unique)
voicelist_flat    = list(chain.from_iterable(x if isinstance(x, list) else [x] for x in voicelist_structured))
# prepare voicelist (reduced, unique)
voicelist_reduced = list(dict.fromkeys(voicelist_flat))  # bewahrt Reihenfolge

foldernames=data['Stuecke']['folders']

# Normalize known legacy source formats before reading LilyPond assignments.
clean_lilypond_sources(foldernames, Path(path_lilypond), conn)

# prepare piece objects
my_piece_list = prepare_piece_list(conn, voicelist_reduced, foldernames, path_lilypond)

# write final output 
write_output(conn, my_piece_list, voicelist_structured, foldernames, replacements_dict_lytex, path_lilypond, path_voices, path_templates)

conn.close()


