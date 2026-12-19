from __future__ import annotations
import sys
from pathlib import Path
BACKEND=Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path: sys.path.insert(0,str(BACKEND))
from fastapi.testclient import TestClient
import app.main as api
import app.advanced_services as adv


def client_for(tmp_path, monkeypatch):
    monkeypatch.setattr(api,"BASE_DIR",tmp_path)
    monkeypatch.setattr(api,"DB_PATH",tmp_path/"data"/"test.db")
    monkeypatch.setattr(api,"UPLOAD_DIR",tmp_path/"uploads")
    monkeypatch.setattr(api,"MODEL_PATH",tmp_path/"model_artifacts"/"missing.joblib")
    api.init_db(); adv.init_advanced_db()
    return TestClient(api.app)


def test_claim_workflow_never_guesses_truth(tmp_path,monkeypatch):
    monkeypatch.setattr(adv,"search_news",lambda q,limit=8:{"status":"ok","items":[],"count":0,"provider":"test"})
    with client_for(tmp_path,monkeypatch) as c:
        r=c.post('/api/verification/claim',json={"claim":"A sufficiently clear claim that requires independent evidence."})
        assert r.status_code==200
        assert r.json()['verdict']=='insufficient_evidence'
        assert r.json()['confidence'] is None
        assert c.get('/api/verification/history').json()['items']


def test_source_registry_and_research_failures_are_explicit(tmp_path,monkeypatch):
    monkeypatch.setattr(adv,"search_news",lambda q,limit=8:{"status":"unavailable","items":[],"count":0,"provider":"test"})
    with client_for(tmp_path,monkeypatch) as c:
        assert c.get('/api/sources/credibility',params={'url':'https://www.reuters.com/world'}).json()['assessment']=='established'
        assert c.get('/api/sources/credibility',params={'url':'https://unknown.example/article'}).json()['assessment']=='unassessed'
        assert c.post('/api/research/search',json={'query':'test topic'}).json()['status']=='unavailable'


def test_password_auth_and_role_protection(tmp_path,monkeypatch):
    with client_for(tmp_path,monkeypatch) as c:
        reg=c.post('/api/auth/register',json={'email':'student@example.com','password':'A-very-strong-password-123'})
        assert reg.status_code==200
        token=reg.json()['access_token']
        assert c.get('/api/auth/me',headers={'Authorization':'Bearer '+token}).json()['user']['role']=='investigator'
        assert c.get('/api/auth/users',headers={'Authorization':'Bearer '+token}).status_code==403
        assert c.post('/api/auth/login',json={'email':'student@example.com','password':'wrong-password'}).status_code==401


def test_media_integrity_does_not_claim_authenticity(tmp_path,monkeypatch):
    with client_for(tmp_path,monkeypatch) as c:
        r=c.post('/api/forensics/image/screen',content=b'example image bytes')
        assert r.status_code==200
        assert r.json()['status']=='detector_not_installed'
        assert r.json()['authenticity_verdict'] is None
        assert len(r.json()['sha256'])==64


def test_model_comparison_reports_missing_benchmark(tmp_path,monkeypatch):
    with client_for(tmp_path,monkeypatch) as c:
        payload=c.get('/api/model/comparison').json()
        assert payload['status']=='not_run'
        assert payload['comparison'] is None


def test_pdf_report_download_for_saved_investigation(tmp_path,monkeypatch):
    with client_for(tmp_path,monkeypatch) as c:
        created=c.post('/api/analyze/text',json={'text':'A sufficiently long sample investigation article for PDF report generation.'}).json()
        report=c.get('/api/reports/'+created['investigation_id']+'.pdf')
        assert report.status_code==200
        assert report.headers['content-type']=='application/pdf'
        assert report.content.startswith(b'%PDF')


def test_admin_can_manage_roles_but_not_self_demote(tmp_path,monkeypatch):
    monkeypatch.setenv('TRUTHLENS_ADMIN_EMAILS','admin@example.com')
    with client_for(tmp_path,monkeypatch) as c:
        admin=c.post('/api/auth/register',json={'email':'admin@example.com','password':'Admin-very-strong-password-123'}).json()
        member=c.post('/api/auth/register',json={'email':'member@example.com','password':'Member-very-strong-password-123'}).json()
        headers={'Authorization':'Bearer '+admin['access_token']}
        member_id=member['user']['id']; admin_id=admin['user']['id']
        changed=c.patch('/api/auth/users/'+member_id+'/role',headers=headers,json={'role':'admin'})
        assert changed.status_code==200 and changed.json()['role']=='admin'
        self_change=c.patch('/api/auth/users/'+admin_id+'/role',headers=headers,json={'role':'investigator'})
        assert self_change.status_code==409


def test_english_wording_signals_are_not_a_truth_verdict(tmp_path,monkeypatch):
    with client_for(tmp_path,monkeypatch) as c:
        r=c.post('/api/language/inspect',json={'text':'This shocking report says share immediately'})
        assert r.status_code==200
        assert r.json()['supported_language']=='English'
        assert 'shocking' in r.json()['sensational_terms']
        assert 'not evidence' in r.json()['caution']
