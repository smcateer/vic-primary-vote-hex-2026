import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from fetch_results import parse_district
from bs4 import BeautifulSoup
HTML='''<h1>Melbourne District results</h1><p>Last updated: Sunday, 29 November 2026 09:55:08</p><p>Formal votes:</p><p>100</p><table><tr><th>Candidate</th><th>Party</th><th>1st pref. votes</th><th>% votes</th></tr><tr><td>A</td><td>Liberal</td><td>20</td><td>20.00%</td></tr><tr><td>B</td><td>The Nationals</td><td>10</td><td>10.00%</td></tr><tr><td>C</td><td>Australian Labor Party</td><td>25</td><td>25.00%</td></tr><tr><td>D</td><td>The Greens</td><td>30</td><td>30.00%</td></tr><tr><td>E</td><td>One Nation Victoria</td><td>5</td><td>5.00%</td></tr><tr><td>F</td><td></td><td>10</td><td>10.00%</td></tr></table>'''
class TestParser(unittest.TestCase):
    def parse(self,html): return parse_district(BeautifulSoup(html,'html.parser'),'Melbourne','https://www.vec.vic.gov.au/')
    def test_counts(self):
        r=self.parse(HTML); self.assertEqual([r[p] for p in ('coalition','labor','greens','one_nation','other')],[30,25,30,5,10])
    def without_timestamp(self):
        return HTML.replace('<p>Last updated: Sunday, 29 November 2026 09:55:08</p>','')
    def declared(self,html):
        return html.replace('</h1>','</h1><div class="election-results-list-view"><h2>Elected member</h2><p>A</p></div>')
    def test_keeps_reported_timestamp(self):
        self.assertEqual(self.parse(HTML)['vec_updated'],'Sunday, 29 November 2026 09:55:08')
    def test_declared_without_timestamp(self):
        result=self.parse(self.declared(self.without_timestamp()))
        self.assertEqual(result['vec_updated'],'')
        self.assertEqual(result['formal_votes'],100)
    def test_provisional_without_timestamp(self):
        with self.assertRaisesRegex(ValueError,'update timestamp'):
            self.parse(self.without_timestamp()+'<footer><h2>Elected member</h2></footer>')
    def test_declared_with_invalid_timestamp(self):
        with self.assertRaisesRegex(ValueError,'update timestamp'):
            self.parse(self.declared(HTML.replace('Sunday, 29 November 2026 09:55:08','unknown')))
    def test_declared_with_inconsistent_count(self):
        html=self.declared(self.without_timestamp()).replace('<p>100</p>','<p>110</p>')
        with self.assertRaisesRegex(ValueError,'inconsistent candidate percentage'):
            self.parse(html)
    def test_incomplete(self):
        with self.assertRaises(ValueError): self.parse(HTML.replace('<p>100</p>','<p>110</p>'))
    def test_missing_candidate(self):
        with self.assertRaises(ValueError): self.parse(HTML.replace('<tr><td>F</td><td></td><td>10</td><td>10.00%</td></tr>',''))
    def test_wrong_district(self):
        with self.assertRaises(ValueError): self.parse(HTML.replace('Melbourne District','Richmond District'))
    def test_no_primary(self):
        with self.assertRaises(ValueError): self.parse(HTML.replace('1st pref. votes','Preferred votes'))
if __name__=='__main__': unittest.main()
