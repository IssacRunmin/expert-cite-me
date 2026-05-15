import copy
import re
from typing import Union, List, Dict

SCHOLAR_SOURCES = {
    "Security": 'source:"Symposium on Security and Privacy" OR source:"Computer and Communications Security" OR source:"Network and Distributed System Security" OR source:NDSS OR source:"Usenix Security Symposium"',
    "Software_TESTING": 'source:"Automated Software Engineering" OR source:"European Software Engineering Conference" OR source:"International Conference on Software Engineering" OR source:"International Symposium on Software Testing and Analysis"',
    "AI": 'source:"Neural Information Processing Systems" OR source:"International Conference on Machine Learning" OR source:"AAAI Conference on Artificial Intelligence" OR source:"International Conference on Learning Representations"',
    "NLP": 'source:"Association for Computational Linguistics" OR source:"Empirical Methods in Natural Language Processing" OR source:"International Joint Conference on Artificial Intelligence"',
    "SmartSensing": 'source:"Mobile Computing and Networking" OR source:"Mobile, Wearable, and Ubiquitous" OR source:"Mobile Systems, Applications" OR source:INFOCOM OR source:"Human Factors in Computing Systems"'
}



# define the paper info dict
class PaperInfo:
    def __init__(self, id:int, title:str, year:int, scholars:dict, publication:str, 
                 authors:str="", url:str="", pdf_url:str="", abstract:str="", 
                 author_ids:List[str]=None, citations:List[Dict[str, "PaperInfo"]]=None,
                 cited_papers:List["PaperInfo"]=None):
        self.ID:int = id
        self.Title:str = title
        self.Year:int = year
        self.Scholars = copy.deepcopy(scholars)
        self.Publication:str = publication
        self.Authors = authors
        if author_ids is None:
            self.AuthorIDs = []
        self.Abstract = abstract
        self.URL = url
        self.PDF = pdf_url
        self.Citations:List["PaperInfo"] = citations or []
        self.CitedPapers: List["PaperInfo"] = cited_papers or []
    
    def __init__(self, info:dict):
        self.ID = info['ID']
        self.Title = info['Title']
        self.Year = info['Year']
        self.Scholars = copy.deepcopy(info['Scholars'])
        self.Publication = info['Publication']
        raw_cit = info.get('Citations')
        if raw_cit is None:
            raw_cit = info.get('citations', [])
        self.Citations = copy.deepcopy(raw_cit)
        self.CitedPapers = copy.deepcopy(info['CitedPapers'])
        self.Authors = info.get('Authors', "")
        self.AuthorIDs = info.get('AuthorIDs', [])
        self.Abstract = info.get('Abstract', "")
        self.URL = info.get('URL', "")
        self.PDF = info.get('PDF', "")
        self.ScholarCitationCount = int(info.get('ScholarCitationCount', 0) or 0)

    @property
    def pdf_name(self):
        pdf_name = self.Title.replace(' ', '_') + '.pdf'
        # replace the special characters so that the file name is valid
        pdf_name = pdf_name.replace('/', '_')
        pdf_name = pdf_name.replace(':', '_')
        pdf_name = pdf_name.replace('?', '')
        pdf_name = pdf_name.replace('$', '')
        return pdf_name
    
    @property
    def pdf_name_with_id_pub(self):
        publication = self.Publication
        # tuncate the publication after "'\d{2}"
        year_match = re.match(r".* '(\d{2})", publication)
        pdf_name = self.pdf_name
        while '__' in pdf_name:
            pdf_name = pdf_name.replace('__', '_')
        if year_match:
            publication = publication[:year_match.end()]
        publication = publication.replace(' ', '')
        if publication.startswith('null'):
            publication = 'arXiv' + publication[4:]
        return f"{self.ID:03d}-[{publication}]{pdf_name}"
        
    # str and display, instead of xxx object at xxx
    def __str__(self):
        return f"{self.Title}"

    def to_json_dict(self) -> dict:
        cites: List[dict] = []
        for x in self.Citations:
            if isinstance(x, PaperInfo):
                cites.append(x.to_json_dict())
            elif isinstance(x, dict):
                cites.append(x)
            else:
                cites.append(x)
        cited: List[dict] = []
        for x in self.CitedPapers:
            if isinstance(x, PaperInfo):
                cited.append(x.to_json_dict())
            elif isinstance(x, dict):
                cited.append(x)
            else:
                cited.append(x)
        return {
            "ID": self.ID,
            "Title": self.Title,
            "Year": self.Year,
            "Scholars": self.Scholars,
            "Publication": self.Publication,
            "Authors": self.Authors,
            "AuthorIDs": self.AuthorIDs,
            "Abstract": self.Abstract,
            "URL": self.URL,
            "PDF": self.PDF,
            "ScholarCitationCount": self.ScholarCitationCount,
            "Citations": cites,
            "CitedPapers": cited
        }