# -*- coding: utf-8 -*-
"""scholarly_get_paper_cited.py

This script is used to search for the cited papers' info of a list of papers.

Usage:
    python scholarly_get_paper_cited.py

"""

__author__ = "Runmin Ou"

import logging

from scholarly import scholarly, ProxyGenerator
import pandas as pd

USE_PROXY = False
CITE_FILL = False

def search_cited(titles: list):
    """
    Search for the cited papers' info of a list of papers.
    :param titles: list of titles of papers
    """
    scholarly.logger.setLevel('DEBUG')
    # log to the stdout
    scholarly.logger.addHandler(logging.StreamHandler())
    # use proxy if USE_PROXY is not None
    if USE_PROXY:
        proxygenerator = ProxyGenerator()
        print('Loading Free Proxies...')
        proxygenerator.FreeProxies()
        # print('Loading Anonymity Proxies...')
        scholarly.use_proxy(proxygenerator)
    # store result into pandas dataframe
    res_pd = pd.DataFrame(columns=['title', 'author', 'autor_id', 'year', 'source', 'url', 'eprint_url'])
    author_ids = set()
    idx = 0
    for i, title in enumerate(titles):
        print(f'Processing {i}th paper...')
        search_query = scholarly.search_single_pub(title)
        # get the cites
        cites = scholarly.citedby(search_query)
        for cite in cites:
            # fill cite using scholarly.fill(cite)
            if CITE_FILL:
                cite = scholarly.fill(cite)
            cite_title:str = cite['bib'].get('title', '')
            pub_year:str = cite['bib'].get('pub_year', '')
            source:str = cite['bib'].get('journal', '')
            if not source:
                source = cite['bib'].get('venue', '')
            authors:str = cite['bib'].get('author', '')
            author_id:list = cite.get('author_id', [])
            pub_url = cite.get('pub_url', '')
            eprint_url = cite.get('eprint_url', '')
            authorid_str = ','.join(author_id)
            res_pd.loc[idx] = [cite_title, authors, authorid_str, pub_year, source, pub_url, eprint_url]
            idx += 0
            # add author ids to the set
            author_ids.update(author_id)
            res_pd.to_csv('cited.csv')
            # dump author ids to a file
            with open('author_ids.txt', 'w') as f:
                for author_id in author_ids:
                    f.write(f'{author_id}\n')


if __name__ == '__main__':
    # read xlsx file for title
    titles = pd.read_excel('data/haixin_duan_cited.xlsx', usecols=['Title'])
    # convert to list
    titles = titles['Title'].tolist()
    search_cited(titles)
