import os, tempfile, unittest, json, email, time
from pathlib import Path
from unittest.mock import patch
from app import main as a

class AgentTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.dir=Path(self.tmp.name)
        self.patch=patch.multiple(a,DATA=self.dir,DB=self.dir/'test.sqlite3',CV=self.dir/'cv.pdf',LIVE=False)
        self.patch.start(); a.init()
        a.pdf('Example Candidate\n\nIndustrial Engineering. Python SQL Excel data analysis. Real data preparation and machine learning project. Optimization and reporting experience.','%s/cv.pdf'%self.dir)
        self.j=a.job('Data Analyst Intern','Example Corp','https://example.com/jobs/123','Internship Python SQL Istanbul','Istanbul','greenhouse',True)
        self.m=a.Match(company='Example Corp',role='Data Analyst Intern',requirement_score=35,technical_score=28,experience_score=18,career_score=10,eligibility='eligible',eligibility_reason='Istanbul',language='English',strengths=['Python'],gaps=['None'],keywords=['Python'],cv_suggestions=['Highlight SQL'],subject='Application – Data Analyst Intern',email_body='Dear Hiring Team,\n\nI am interested in your internship.\n\nBest regards,\nExample Candidate',cover_letter='Dear Hiring Team,\n\nI am applying for the internship.\n\nBest regards,\nExample Candidate',linkedin_message='Hello, I am interested.',followup_message='Thank you.',form_answers=[],deadline='unknown',pay='unknown',start_date='unknown',duration='unknown',work_model='on-site',recruiter_evidence='unknown')
    def tearDown(self): self.patch.stop(); self.tmp.cleanup()
    def test_attachments_and_no_third_party_recipient(self):
        cover=self.dir/'cover.pdf'; a.pdf(self.m.cover_letter,cover); i=a.key(self.j['url']); mail=a.msg(self.j,self.m,i,cover)
        self.assertIsNone(mail['To']); self.assertEqual(len(list(mail.iter_attachments())),2)
        self.assertEqual(a.save_draft(mail,i),'local_dry_run'); self.assertTrue((self.dir/'outbox'/f'{i}.eml').exists())
        parsed=email.message_from_bytes((self.dir/'outbox'/f'{i}.eml').read_bytes()); self.assertIn('Candidate_CV.pdf',[p.get_filename() for p in parsed.walk()])
    def test_dedup_and_digest(self):
        a.ingest([self.j,self.j]); i=a.key(self.j['url']); m=self.m.model_dump(); m['score']=self.m.score
        a.mark(i,'ready',m,'local_dry_run',True)
        with a.db() as c: self.assertEqual(c.execute('select count(*) from jobs').fetchone()[0],1)
        cutoff=a.epoch()+60
        r=a.digest(cutoff); self.assertEqual(r['count'],1); self.assertEqual(r['status'],'local_dry_run')
        self.assertEqual(a.digest(cutoff+3600)['status'],'no_new_results')
        self.assertIn('Example Corp',(self.dir/'digests'/f'{cutoff}.txt').read_text())
    def test_owner_guard(self):
        with patch.dict(os.environ,{'APPROVAL_EMAIL':'outside@example.com'}):
            with self.assertRaises(ValueError): a.address()
    def test_eligibility_gate_and_scan(self):
        a.ingest([self.j]); a.meta('last_ats',a.epoch()); a.meta('last_web',a.epoch())
        with patch.object(a,'analyze',return_value=self.m),patch.object(a,'hr_links',return_value=[]):
            self.assertEqual(a.scan()['new_reports'],1)
            self.assertEqual(a.scan()['new_reports'],0)
    def test_snippet_is_not_verified(self):
        j={**self.j,'url':'https://example.com/lead','verified':False,'source':'public search snippet'}; a.ingest([j]); a.meta('last_ats',a.epoch()); a.meta('last_web',a.epoch())
        with patch.object(a,'analyze',return_value=self.m),patch.object(a,'hr_links',return_value=[]): a.scan()
        with a.db() as c: self.assertEqual(c.execute('select status from jobs').fetchone()[0],'lead')
        self.assertFalse((self.dir/'outbox').exists())
if __name__=='__main__': unittest.main()
