import os
import logging

from scholarly import scholarly, ProxyGenerator
import pandas as pd

SINCE_YEAR = 2019
# Source query to limit search to top security conferences
SOURCE_QUERY = 'source:"Symposium on Security and Privacy" OR \
 source:"Computer and Communications Security" OR \
 source:"Network and Distributed System Security" OR \
 source:NDSS OR \
 source:"Usenix Security Symposium"'
START_IDX = 0

KEY_WORD = 'network security strategy'

PROXY_FILE = False

def main():
    # read csv file
    csv_file = 'papers.csv'
    if os.path.exists(csv_file):
        res_pd = pd.read_csv(csv_file)
        start_idx = res_pd.index[-1] + 1
    else:
        res_pd = pd.DataFrame(columns=['title', 'author', 'autor_id', 'year', 'source', 'url'])
        start_idx = START_IDX
    scholarly.logger.setLevel('DEBUG')
    # log to the stdout
    scholarly.logger.addHandler(logging.StreamHandler())
    # use proxy if PROXY_FILE is not None
    if PROXY_FILE:
        proxygenerator = ProxyGenerator()
        print('Loading Free Proxies...')
        proxygenerator.FreeProxies()
        # print('Loading Anonymity Proxies...')
        scholarly.use_proxy(proxygenerator)
    print(f'Start index: {start_idx}')
    search_query = scholarly.search_pubs(f'{KEY_WORD} {SOURCE_QUERY}', patents=False, citations=False, year_low=SINCE_YEAR, start_index=start_idx)
    
    for i, pub in enumerate(search_query):
        print(f'Processing {start_idx+i}th paper...')
        res_pd.loc[start_idx+i] = [pub.bib['title'], pub.bib['author'], pub.bib['author_id'], pub.bib['pub_year'], pub.bib.get('journal', ''), pub.bib['eprint_url']]
        res_pd.to_csv(csv_file)

if __name__ == '__main__':
    main()
