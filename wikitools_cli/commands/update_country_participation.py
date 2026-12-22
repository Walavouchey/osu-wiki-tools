#!/usr/bin/env python3
# noqa: EXE001, RUF100
import os
import sys

TOURNAMENTS_PATH = 'wiki/Tournaments/'
OFFICIAL_TOURNAMENTS = ['OWC', 'TWC', 'CWC', 'MWC']
COUNTRIES_TO_EXCLUDE = ['Argentina/Colombia', 'Austria - Germany', 'Brazil-Chile', 'Czech Republic/Poland', 'Denmark-Norway', 'El Salvador-Venezuela', 'Italy-Netherlands', 'Russian Federation/Ukraine', 'TBD']


# Extracts the contents from a single row in a table and returns them as a list
def read_table_row(line):
    return [s.strip() for s in line.split('|') if len(s) > 0]


# Extracts all tables with a certain header from a given file and stores them in a list
# Each table itself is stored as a list containing its rows
def extract_tables(file, header, limit=0):
    tables = []
    table_rows = []
    table = False

    with open(file, encoding='utf-8') as f:
        for line in f:
            # Find beginning of table
            if line == header + '\n':
                table = True

            # Find end of table
            if not line.startswith('|'):
                table = False

                if len(table_rows) > 0:
                    tables.append(table_rows[2:])
                    if len(tables) == limit:
                        break

                table_rows = []

            if table:
                table_rows.append(line)

    return tables


# Converts a country's name as listed in the tournament articles to its clean name
def clean_up_country(country):
    country = country.replace('*', '')

    if country.endswith((' A', ' B')):
        country = country[:-2]

    # Both Czech Republic/Czechia and Türkiye/Turkey are used in various tournament articles, but should be combined for this article

    if country == 'Czech Republic':
        country = 'Czechia'

    if country == 'Türkiye':
        country = 'Turkey'

    return country


# Returns a sorted list of all instalments in an official tournament
def get_instalments(tournament):
    instalments = [file for file in os.listdir(TOURNAMENTS_PATH + tournament) if '.' not in file]

    # Exclude tournaments that don't have a participants list yet (registration phase)
    # This also excludes CWC #1 because it wasn't country-based (excluded in this article)
    instalments = [file for file in instalments if len(extract_tables(TOURNAMENTS_PATH + f'{tournament}/{file}/en.md', '|  | Country | Members |')) > 0]

    if tournament == 'MWC':
        # 2014 was split into 4K and 7K, 2015 only had 4K
        for instalment in ['2014', '2015']:
            instalments.remove(instalment)

        # 7K world cups take place before 4K
        instalments.sort(key=lambda instalment: (instalment[:4], '4K' in instalment))

        # Except for MWC 2014
        for instalment in ['2015_4K', '2014_7K', '2014_4K']:
            instalments.insert(0, instalment)

        return [instalment.replace('_', ' ') for instalment in instalments]

    instalments.sort(key=lambda instalment: int(instalment))

    if tournament == 'TWC':
        instalments.remove('3')
        instalments.insert(2, '3')

    return instalments


# A bit annoying that MWC 2014 4K and 7K are documented in the same article
def instalment_to_directory(tournament, instalment):
    if tournament == 'MWC' and ('2014' in instalment or '2015' in instalment):
        return f'{tournament}/{instalment[:4]}'
    return tournament + '/' + instalment.replace(' ', '_')


# For a given official tournament, returns a dict containing all countries that participated and which instalments they participated in
def get_participations(tournament):
    country_participations = {}

    # Skip MWC 2014 7K because it doesn't have its own article
    for instalment in get_instalments(tournament):
        if instalment == '2014 7K':
            continue

        file = TOURNAMENTS_PATH + f'{instalment_to_directory(tournament, instalment)}/en.md'
        participants_tables = extract_tables(file, '|  | Country | Members |', limit=2)

        # Fetch all participants tables (there's only one, except for MWC 2014)
        for i in range(len(participants_tables)):
            if i == 1:
                instalment = '2014 7K'

            participants = participants_tables[i]

            for line in participants:
                row = read_table_row(line)
                flag = row[0]
                country = clean_up_country(row[1])

                if country in COUNTRIES_TO_EXCLUDE:
                    continue

                country_with_flag = f'{flag} {country}'

                if country_with_flag not in country_participations:
                    country_participations[country_with_flag] = [instalment]
                elif instalment not in country_participations[country_with_flag]:
                    country_participations[country_with_flag].append(instalment)

    return country_participations


# For a given official tournament, generates the corresponding attendance table (as a list containing its rows) for the article
# country_participations must be a dict as returned by get_participations
def generate_attendance_table(tournament, country_participations):
    table = []

    header = '| Country |'
    columns = '| :-- |'
    total = '| **Total** |'

    instalments = get_instalments(tournament)

    for instalment in instalments:
        header += f' [{instalment}](/wiki/Tournaments/{instalment_to_directory(tournament, instalment)}) |'
        columns += ' :-: |'
        total += f' {len([country for country in country_participations if instalment in country_participations[country]])} |'

    table.append(header + '\n')
    table.append(columns + '\n')

    for country in sorted(country_participations, key=lambda c: c.split('}:: ')[-1]):
        row = f'| {country} |'
        for instalment in instalments:
            row += f' ![][{str(instalment in country_participations[country]).lower()}] |'
        table.append(row + '\n')

    table.append(total + '\n')

    return table


# Returns a list containing five dicts, which store how often each country appeared in the top 3 of each official tournament (and overall)
def get_placements():
    tables = extract_tables(TOURNAMENTS_PATH + 'en.md', '| Name | Start | End | ![Gold crown][GCrown] | ![Silver crown][SCrown] | ![Bronze crown][BCrown] |', limit=4)
    all_rankings = []
    general_ranking = {}

    for table in tables:
        country_placements = {}

        for line in table:
            row = read_table_row(line)

            # Excluding this one like in get_instalments
            if row[0] == '[Catch the Beat World Cup](CWC/1)':
                continue

            for i in range(3):
                country = clean_up_country(row[i+3])
                if country.split('}:: ')[-1] in COUNTRIES_TO_EXCLUDE:
                    continue

                if country not in country_placements:
                    country_placements[country] = [0, 0, 0]
                country_placements[country][i] += 1

                if country not in general_ranking:
                    general_ranking[country] = [0, 0, 0]
                general_ranking[country][i] += 1

        all_rankings.append(country_placements)

    all_rankings.insert(0, general_ranking)

    return all_rankings


# For a given official tournament (or overall), generates the corresponding ranking table (as a list containing its rows) for the article
# country_placements must be a dict as contained in a list returned by get_placements
def generate_ranking_table(country_placements):
    table = ['| Rank | Country | ![][GCrown] | ![][SCrown] | ![][BCrown] |\n', '| :-: | :-- | :-: | :-: | :-: |\n']
    rank = 1

    for country in sorted(country_placements, key=lambda c: [-i for i in country_placements[c]]):
        row = f'| {rank} | {country} |'
        for i in range(3):
            n = country_placements[country][i]
            row += f' {n if n > 0 else ''} |'
        rank += 1
        table.append(row + '\n')

    return table


# Given the participation and placement data for all countries and official tournaments, writes these contents to the article
# all_tournaments must be a dict containing a country_participations dict (as returned by get_participations) for each official tournament
# all_rankings must be a list as returned by get_placements
def write_to_file(all_tournaments, all_rankings):
    ctpiot = TOURNAMENTS_PATH + 'Countries_that_participated_in_osu!_tournaments/en.md'

    original = []
    with open(ctpiot, encoding='utf-8') as f:
        original = f.readlines()

    new = []

    # 0 = before ranking tables, 1 = general ranking, 2 = in between, 3 = osu! ranking, etc.
    state = 0

    for line in original:
        # even state = not in table
        if state%2 == 0 and '| Country |' in line:
            state += 1
            if state < 10:
                i = int((state - 1)/2) # game mode/total
                new.extend(generate_ranking_table(all_rankings[i]))
            else:
                i = int((state - 1)/2 - 5) # game mode
                tournament = list(all_tournaments)[i]
                new.extend(generate_attendance_table(tournament, all_tournaments[tournament]))
        if state%2 != 0 and not line.startswith('|'):
            state += 1

        if state%2 == 0:
            new.append(line)

    with open(ctpiot, 'w', encoding='utf-8') as f:
        f.writelines(new)


def main(*args):
    all_tournaments = {tournament:get_participations(tournament) for tournament in OFFICIAL_TOURNAMENTS}
    all_rankings = get_placements()

    write_to_file(all_tournaments, all_rankings)

    return 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
