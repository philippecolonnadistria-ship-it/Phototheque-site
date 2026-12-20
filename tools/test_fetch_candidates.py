import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('fetch', Path(__file__).with_name('fetch-aic-candidates.py'))
fetch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch)

class CandidateTests(unittest.TestCase):
    def test_filter_and_deduplicate(self):
        good = dict(id=1,title='Example',image_id='abc',is_public_domain=True)
        rows = [dict(good,id=2,is_public_domain=False),dict(good,id=3,image_id=None),good,good,dict(good,id=4)]
        result = fetch.collect(2,lambda url: {'data':rows,'config':{'iiif_url':'https://example.org/iiif'}})
        self.assertEqual([x['id'] for x in result],[1,4])
        self.assertTrue(all(x['review_status']=='pending' and x['title_fr'] is None for x in result))
        self.assertEqual(result[0]['image_url'],'https://example.org/iiif/abc/full/843,/0/default.jpg')
    def test_empty_fails_closed(self):
        with self.assertRaises(RuntimeError):
            fetch.collect(1,lambda url: {'data':[]})
    def test_pagination(self):
        pages = iter([{'data':[dict(id=i,title='Example',image_id=str(i),is_public_domain=True)],'config':{'iiif_url':'https://example.org'}} for i in (1,2)])
        with patch.object(fetch.time,'sleep'):
            self.assertEqual(len(fetch.collect(2,lambda url: next(pages))),2)

if __name__ == '__main__': unittest.main()
