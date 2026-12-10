"""Rule-based conversation tests use fictional details, not microphone audio."""
import json
import pytest

from app.services.request_details import extract_conversation


@pytest.mark.parametrize('text, expected', [
    ("I'm Ananya Rao, and I live in Mangalore.", {'full_name': 'Ananya Rao', 'city': 'Mangalore'}),
    ("My name is Suresh Kumar. I was born on 12 May 1950.", {'full_name': 'Suresh Kumar', 'date_of_birth': '1950-05-12'}),
    ("Hello, please help me. My name is Priya and my birthday is 8 August 1960.", {'full_name': 'Priya', 'date_of_birth': '1960-08-08'}),
    ("People call me Farah Khan. My birthday is August 15, 1958.", {'full_name': 'Farah Khan', 'date_of_birth': '1958-08-15'}),
    ("I was born on the 15th of August, 1958.", {'date_of_birth': '1958-08-15'}),
    ("August 15, 1958 is my birthday.", {'date_of_birth': '1958-08-15'}),
    ("Actually, my address is Udupi, not Mangalore.", {'address': 'Udupi'}),
    ("Actually, my address is not Mangalore. It is Udupi.", {'address': 'Udupi'}),
    ("I'm 72 years old, but I don't remember my exact birth date.", {'age': '72'}),
    ("I am sixty eight years old.", {'age': '68'}),
    ("My phone number is nine eight seven six five four three two one zero.", {'phone': '9876543210'}),
    ("My email address is priya@example.org.", {'email': 'priya@example.org'}),
    ("My annual income is one lakh rupees.", {'annual_income': '100000'}),
    ("Can you explain what annual income means?", {}),
    ("I already told you my name. Please use it.", {}),
])
def test_expressions(text, expected):
    assert extract_conversation(text).values == expected


def test_ambiguous_or_conflicting_data_is_not_guessed():
    assert extract_conversation('My birthday is 03/04/1950.').uncertain == {'date_of_birth'}
    assert extract_conversation('My birthday is February 30, 1950.').uncertain == {'date_of_birth'}
    assert extract_conversation('My name is Alice. My name is Bob.').uncertain == {'full_name'}
    assert not extract_conversation("I'm looking for help.").values


def turn(client, headers, page, text, task=None):
    data = {'language': 'en', 'transcript': text, 'page_context': json.dumps(page)}
    if task: data['task_id'] = task
    response = client.post('/v1/voice/turn', headers=headers, data=data)
    assert response.status_code == 200, response.text
    return response.json()


def conversation_page():
    return {'url': 'https://example.org/form', 'title': 'Application', 'fields': [
        {'field_id': 'name', 'label': 'Applicant full name', 'type': 'text', 'required': True},
        {'field_id': 'dob', 'label': 'Date of birth', 'type': 'date', 'required': True},
        {'field_id': 'age', 'label': 'Age', 'type': 'number'},
        {'field_id': 'city', 'label': 'City', 'type': 'text'},
        {'field_id': 'address', 'label': 'Residential address', 'type': 'textarea', 'required': True},
        {'field_id': 'income', 'label': 'Annual income', 'type': 'number'},
    ]}


def proposals(payload): return {p['field_id']: p for p in payload['proposals']}


def test_conversation_accumulates_corrects_explains_and_approves(client, new_user):
    _, headers = new_user
    page = conversation_page()
    first = turn(client, headers, page, 'Hi, I need help completing this pension application.')
    assert first['intent']['name'] == 'fill_form'
    task = first['task_id']
    named = turn(client, headers, page, "I'm Ananya Rao, and I live in Mangalore.", task)
    assert named['intent']['name'] == 'provide_details'
    assert proposals(named)['name']['proposed_value'] == 'Ananya Rao'
    assert proposals(named)['city']['proposed_value'] == 'Mangalore'
    assert all(m['field_id'] != 'name' for m in named['missing'])
    born = turn(client, headers, page, 'I was born on August 15, 1958.', task)
    assert proposals(born)['name']['proposed_value'] == 'Ananya Rao'
    assert proposals(born)['dob']['proposed_value'] == '1958-08-15'
    age = turn(client, headers, page, "I'm 68 years old.", task)
    assert proposals(age)['age']['proposed_value'] == '68'
    explained = turn(client, headers, page, 'Can you explain what annual income means?', task)
    assert explained['intent']['name'] == 'explain_field'
    assert 'income' in explained['assistant_message']['text'].lower()
    assert proposals(explained)['name']['proposed_value'] == 'Ananya Rao'
    corrected = turn(client, headers, page, 'Actually, my address is Udupi, not Mangalore.', task)
    assert corrected['intent']['name'] == 'correct_details'
    assert proposals(corrected)['address']['proposed_value'] == 'Udupi'
    assert proposals(corrected)['city']['proposed_value'] is None
    assert len([p for p in corrected['proposals'] if p['field_id'] == 'address']) == 1
    reused = turn(client, headers, page, 'I already told you my name. Please use it.', task)
    assert proposals(reused)['name']['proposed_value'] == 'Ananya Rao'
    assert proposals(reused)['dob']['proposed_value'] == '1958-08-15'
    response = client.post(f'/v1/tasks/{task}/approve', headers=headers, json={'approved': [
        {'field_id': 'name', 'value': 'Ananya Rao'}, {'field_id': 'dob', 'value': '1958-08-15'}]})
    assert response.status_code == 200
    assert {p['field_id']: p['value'] for p in response.json()['fill_plan']} == {'name': 'Ananya Rao', 'dob': '1958-08-15'}


def test_missing_age_date_ambiguity_and_short_answer(client, new_user):
    _, headers = new_user
    page = conversation_page()
    payload = turn(client, headers, page, 'Help me fill this form.')
    task = payload['task_id']
    answer = turn(client, headers, page, 'Priya Rao', task)
    assert proposals(answer)['name']['proposed_value'] == 'Priya Rao'
    age = turn(client, headers, page, "I'm 72 years old, but I don't remember my exact birth date.", task)
    assert proposals(age)['age']['proposed_value'] == '72'
    assert proposals(age)['dob']['proposed_value'] is None
    ambiguous = turn(client, headers, page, 'My birthday is 03/04/1950.', task)
    assert proposals(ambiguous)['dob']['status'] == 'uncertain'
    assert proposals(ambiguous)['dob']['proposed_value'] is None
    valid = turn(client, headers, page, 'My birthday is April 3, 1950.', task)
    assert proposals(valid)['dob']['proposed_value'] == '1950-04-03'


def test_memory_does_not_leak_across_pages(client, new_user):
    _, headers = new_user
    page = conversation_page()
    first = turn(client, headers, page, "I'm Ananya Rao.")
    other = {**page, 'url': 'https://example.org/other'}
    second = turn(client, headers, other, 'Please help me fill this form.', first['task_id'])
    assert proposals(second)['name']['proposed_value'] is None


def test_city_alone_never_becomes_complete_address(client, new_user):
    _, headers = new_user
    page = conversation_page()
    page['fields'] = [p for p in page['fields'] if p['field_id'] != 'city']
    first = turn(client, headers, page, 'I live in Mangalore.')
    address = proposals(first)['address']
    assert address['status'] == 'uncertain'
    assert 'complete address' in address['explanation']
    assert 'full address' in ' '.join(m['question'] for m in first['missing'])


def test_detected_field_label_and_normalized_contact_values(client, new_user):
    _, headers = new_user
    page = conversation_page()
    page['fields'] += [
        {'field_id': 'job', 'label': 'Profession', 'type': 'text'},
        {'field_id': 'phone', 'label': 'Mobile number', 'type': 'tel'},
        {'field_id': 'email', 'label': 'Email', 'type': 'email'},
    ]
    first = turn(client, headers, page, 'My profession is teacher.')
    assert proposals(first)['job']['proposed_value'] == 'teacher'
    task = first['task_id']
    second = turn(client, headers, page, 'My annual income is one lakh rupees.', task)
    assert proposals(second)['income']['proposed_value'] == '100000'
    third = turn(client, headers, page, 'My phone number is nine eight seven six five four three two one zero.', task)
    assert proposals(third)['phone']['proposed_value'] == '9876543210'
    fourth = turn(client, headers, page, 'My email is priya at example dot org.', task)
    assert proposals(fourth)['email']['proposed_value'] == 'priya@example.org'
    assert proposals(fourth)['job']['proposed_value'] == 'teacher'


def test_correction_and_ambiguous_override_do_not_leave_old_values(client, new_user):
    _, headers = new_user
    page = conversation_page()
    first = turn(client, headers, page, 'My name is Fatima Ali. My birthday is 14 June 1962.')
    corrected = turn(client, headers, page, 'Actually, my name is Meera Nair.', first['task_id'])
    assert proposals(corrected)['name']['proposed_value'] == 'Meera Nair'
    assert proposals(corrected)['dob']['proposed_value'] == '1962-06-14'
    ambiguous = turn(client, headers, page, 'My birthday is 03/04/1962.', first['task_id'])
    assert proposals(ambiguous)['dob']['proposed_value'] is None
    again = turn(client, headers, page, 'Please use my details.', first['task_id'])
    assert proposals(again)['dob']['status'] == 'uncertain'
    assert proposals(again)['dob']['proposed_value'] is None
