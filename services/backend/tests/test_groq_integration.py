"""Mocked Groq protocol and task integration; does not exercise the live API."""
from __future__ import annotations
import json
import httpx
import pytest
from app.core.config import settings
from app.providers.chat_groq import FieldClaim, supported_claim
from app.providers import speech_groq


@pytest.fixture
def groq(monkeypatch):
    monkeypatch.setattr(settings, 'speech_provider', 'groq')
    monkeypatch.setattr(settings, 'llm_provider', 'groq')
    monkeypatch.setattr(settings, 'groq_api_key', 'test-key-not-a-real-secret')
    monkeypatch.setattr(settings, 'groq_stt_model', 'whisper-large-v3')
    monkeypatch.setattr(settings, 'groq_chat_model', 'openai/gpt-oss-20b')


def transport(monkeypatch, handler):
    original = httpx.AsyncClient
    def client(**kwargs):
        return original(transport=httpx.MockTransport(handler), **kwargs)
    monkeypatch.setattr(httpx, 'AsyncClient', client)


@pytest.mark.parametrize('language, hint, detected', [('en','en','english'), ('hi','hi','hindi'), ('kn','kn','kannada'), ('auto',None,'kannada')])
def test_transcription_multipart_language_and_response(client, auth_headers, groq, monkeypatch, language, hint, detected):
    captured = []
    async def handler(request):
        captured.append((request, await request.aread()))
        return httpx.Response(200, json={'text': 'ನಮಸ್ಕಾರ', 'language': detected, 'duration': 2.5})
    transport(monkeypatch, handler)
    response = client.post('/v1/voice/transcribe', headers=auth_headers, data={'language': language, 'prompt': 'pension'}, files={'file': ('speech.webm', b'actual-webm-bytes', 'audio/webm;codecs=opus')})
    assert response.status_code == 200, response.text
    assert response.json()['transcript'] == 'ನಮಸ್ಕಾರ'
    assert response.json()['language'] == (hint or 'kn')
    assert response.json()['provider'] == 'groq' and response.json()['duration_ms'] == 2500
    req, body = captured[0]
    assert str(req.url) == speech_groq.URL
    assert req.headers['authorization'] == 'Bearer test-key-not-a-real-secret'
    assert b'actual-webm-bytes' in body and b'name="file"' in body and b'whisper-large-v3' in body
    assert b'verbose_json' in body and b'name="prompt"' in body and b'name="temperature"' in body
    if hint: assert b'name="language"' in body and hint.encode() in body
    else: assert b'name="language"' not in body


def test_transcription_validation_and_no_simulated_fallback(client, auth_headers, groq, monkeypatch):
    assert client.post('/v1/voice/transcribe', headers=auth_headers, files={'file': ('x.webm', b'', 'audio/webm')}).status_code == 422
    assert client.post('/v1/voice/transcribe', headers=auth_headers, files={'file': ('x.txt', b'abc', 'text/plain')}).status_code == 415
    assert client.post('/v1/voice/transcribe', headers=auth_headers, data={'language': 'fr'}, files={'file': ('x.webm', b'abc', 'audio/webm')}).status_code == 422
    monkeypatch.setattr(settings, 'groq_api_key', '')
    response = client.post('/v1/voice/transcribe', headers=auth_headers, files={'file': ('x.webm', b'abc', 'audio/webm')})
    assert response.status_code == 503 and 'GROQ_API_KEY' in response.text
    monkeypatch.setattr(settings, 'speech_provider', 'demo')
    assert client.post('/v1/voice/transcribe', headers=auth_headers, files={'file': ('x.webm', b'abc', 'audio/webm')}).status_code == 503


@pytest.mark.parametrize('code, expected', [(401,503), (403,503), (429,503), (400,422)])
def test_transcription_groq_error(client, auth_headers, groq, monkeypatch, code, expected):
    async def handler(_request): return httpx.Response(code, text='secret provider detail')
    transport(monkeypatch, handler)
    response = client.post('/v1/voice/transcribe', headers=auth_headers, files={'file': ('x.webm', b'abc', 'audio/webm')})
    assert response.status_code == expected
    assert 'secret provider detail' not in response.text


def test_empty_provider_transcript_and_network_error(client, auth_headers, groq, monkeypatch):
    async def handler(_request): return httpx.Response(200, json={'text': ''})
    transport(monkeypatch, handler)
    result = client.post('/v1/voice/transcribe', headers=auth_headers, files={'file': ('x.webm', b'abc', 'audio/webm')})
    assert result.status_code == 422


def test_untrusted_claims_need_evidence():
    assert not supported_claim(FieldClaim(key='full_name', value='Fictional Person', evidence='Hello'), 'Hello', {'full_name'})
    assert not supported_claim(FieldClaim(key='city', value='Mangalore', evidence='not Mangalore'), 'not Mangalore', {'city'})
    assert supported_claim(FieldClaim(key='date_of_birth', value='1958-08-15', evidence='born on August 15, 1958'), 'I was born on August 15, 1958', {'date_of_birth'})
    assert not supported_claim(FieldClaim(key='date_of_birth', value='1950-03-04', evidence='born on 03/04/1950'), 'born on 03/04/1950', {'date_of_birth'})


def test_mocked_groq_chat_multiturn_mapping_and_approval(client, new_user, groq, monkeypatch):
    _, headers = new_user
    page = {'url':'https://example.org/pension', 'fields': [
        {'field_id':'n', 'label':'Applicant full name', 'type':'text', 'required':True},
        {'field_id':'d', 'label':'Date of birth', 'type':'date', 'required':True},
        {'field_id':'c', 'label':'City', 'type':'text'},
    ]}
    received = []
    def result(intent, fields):
        return {'intent':intent, 'response':'Please review your information.', 'fields':fields, 'needs_clarification':False, 'clarification_question':None}
    responses = [
        result('provide_details', [{'key':'full_name','value':'Ananya Rao','evidence':"I'm Ananya Rao"}, {'key':'full_name','value':'Invented Name','evidence':"I'm Ananya Rao"}]),
        result('provide_details', [{'key':'date_of_birth','value':'1958-08-15','evidence':'born on August 15, 1958'}]),
        result('provide_details', [{'key':'city','value':'Mangalore','evidence':'I live in Mangalore'}]),
        result('correct_details', [{'key':'city','value':'Udupi','evidence':'I live in Udupi, not Mangalore'}]),
    ]
    async def handler(request):
        payload = json.loads((await request.aread()).decode())
        received.append(payload)
        return httpx.Response(200, json={'choices':[{'message':{'content':json.dumps(responses.pop(0))}}]})
    transport(monkeypatch, handler)
    task = None
    for text in ["I'm Ananya Rao.", 'I was born on August 15, 1958.', 'I live in Mangalore.', 'Actually, I live in Udupi, not Mangalore.']:
        data = {'language':'en', 'transcript':text, 'page_context':json.dumps(page)}
        if task: data['task_id'] = task
        response = client.post('/v1/voice/turn', headers=headers, data=data)
        assert response.status_code == 200, response.text
        turn = response.json(); task = turn['task_id']
    proposals = {p['field_id']:p for p in turn['proposals']}
    assert proposals['n']['proposed_value'] == 'Ananya Rao'
    assert proposals['d']['proposed_value'] == '1958-08-15'
    assert proposals['c']['proposed_value'] == 'Udupi'
    assert all(p['source'] == 'user_input' for p in proposals.values())
    assert received[0]['response_format']['json_schema']['strict'] is True
    context = json.loads(received[-1]['messages'][1]['content'])
    assert context['previously_supplied']['full_name'] == 'Ananya Rao'
    assert context['form_fields'] and context['existing_proposals']
    response = client.post(f'/v1/tasks/{task}/approve', headers=headers, json={'approved':[{'field_id':'n','value':'Ananya Rao'}, {'field_id':'d','value':'1958-08-15'}]})
    assert response.status_code == 200 and len(response.json()['fill_plan']) == 2


@pytest.mark.parametrize('language, text, value', [('hi','मेरा नाम अनन्या है।','अनन्या'), ('kn','ನನ್ನ ಹೆಸರು ಅನನ್ಯಾ.','ಅನನ್ಯಾ'), ('en','My name is Ananya.','Ananya')])
def test_groq_language_claims_preserve_original_script(client, new_user, groq, monkeypatch, language, text, value):
    _, headers = new_user
    async def handler(_request):
        output = {'intent':'provide_details','response':'Please check.', 'fields':[{'key':'full_name','value':value,'evidence':text}], 'needs_clarification':False,'clarification_question':None}
        return httpx.Response(200, json={'choices':[{'message':{'content':json.dumps(output, ensure_ascii=False)}}]})
    transport(monkeypatch, handler)
    page = {'url':'https://example.org', 'fields':[{'field_id':'n','label':'Full name','type':'text'}]}
    response = client.post('/v1/voice/turn', headers=headers, data={'language':language, 'transcript':text, 'page_context':json.dumps(page)})
    assert response.status_code == 200, response.text
    assert response.json()['proposals'][0]['proposed_value'] == value


def test_provider_status_and_size_limit(client, auth_headers, groq, monkeypatch):
    from app.services import speech_service
    status = client.get('/v1/providers/status', headers=auth_headers).json()
    assert status['speech']['provider'] == 'groq' and status['speech']['configured'] is True
    assert status['llm']['provider'] == 'groq' and status['llm']['configured'] is True
    monkeypatch.setattr(settings, 'groq_api_key', '')
    status = client.get('/v1/providers/status', headers=auth_headers).json()
    assert not status['speech']['configured'] and not status['llm']['configured']
    monkeypatch.setattr(speech_service, 'MAX_AUDIO_BYTES', 3)
    result = client.post('/v1/voice/transcribe', headers=auth_headers, files={'file':('x.webm', b'1234', 'audio/webm')})
    assert result.status_code == 413


@pytest.mark.parametrize('provider_result', [httpx.Response(401), httpx.Response(200, json={'choices': [{'message': {'content':'invalid json'}}]})])
def test_chat_failure_returns_error_without_silent_rules_fallback(client, new_user, groq, monkeypatch, provider_result):
    _, headers = new_user
    async def handler(_request): return provider_result
    transport(monkeypatch, handler)
    response = client.post('/v1/voice/turn', headers=headers, data={'language':'en', 'transcript':'Hello'})
    assert response.status_code in (502, 503)
    assert 'test-key-not-a-real-secret' not in response.text


def test_unknown_or_ambiguous_dates_never_replace_with_a_guess(client, new_user, groq, monkeypatch):
    _, headers = new_user
    async def handler(_request):
        result = {'intent':'provide_details', 'response':'Please verify.', 'fields':[{'key':'date_of_birth','value':'03/04/1950','evidence':'My birthday is 03/04/1950'}], 'needs_clarification':True, 'clarification_question':'Which month is it?'}
        return httpx.Response(200, json={'choices':[{'message':{'content':json.dumps(result)}}]})
    transport(monkeypatch, handler)
    page = {'url':'https://example.org', 'fields':[{'field_id':'dob','label':'Date of birth','type':'date','required':True}]}
    response = client.post('/v1/voice/turn', headers=headers, data={'language':'en','transcript':'My birthday is 03/04/1950.', 'page_context':json.dumps(page)})
    assert response.status_code == 200
    proposal = response.json()['proposals'][0]
    assert proposal['status'] == 'uncertain' and proposal['proposed_value'] is None
    assert response.json()['clarification'] == 'Which month is it?'


def test_transcription_network_failure_is_actionable(client, auth_headers, groq, monkeypatch):
    async def handler(request): raise httpx.ConnectError('no connection', request=request)
    transport(monkeypatch, handler)
    response = client.post('/v1/voice/transcribe', headers=auth_headers, files={'file':('x.webm', b'abc', 'audio/webm')})
    assert response.status_code == 503
    assert 'could not be reached' in response.json()['detail']


def test_failed_cross_page_chat_does_not_transfer_session_memory(client, new_user, groq, monkeypatch):
    _, headers = new_user
    responses = [
        httpx.Response(200, json={'choices':[{'message':{'content':json.dumps({'intent':'provide_details','response':'Please review.', 'fields':[{'key':'full_name','value':'Priya Rao','evidence':'My name is Priya Rao'}], 'needs_clarification':False,'clarification_question':None})}}]}),
        httpx.Response(503),
        httpx.Response(200, json={'choices':[{'message':{'content':json.dumps({'intent':'form_assistance','response':'I can help.', 'fields':[], 'needs_clarification':False,'clarification_question':None})}}]})
    ]
    async def handler(_request): return responses.pop(0)
    transport(monkeypatch, handler)
    page = {'url':'https://example.org/first', 'fields':[{'field_id':'n','label':'Full name','type':'text'}]}
    def call(p, text, task=None):
        return client.post('/v1/voice/turn', headers=headers, data={'language':'en','transcript':text,'page_context':json.dumps(p), **({'task_id':task} if task else {})})
    first = call(page, 'My name is Priya Rao.').json()
    other = {**page, 'url':'https://example.org/second'}
    assert call(other, 'Help me fill this form.', first['task_id']).status_code == 502
    result = call(other, 'Help me fill this form.', first['task_id']).json()
    assert result['proposals'][0]['proposed_value'] is None
