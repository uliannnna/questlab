from test_workflow import app, client


def test_metrics_observe_success_and_rejection_without_private_labels(client):
    assert client.get('/api/health').status_code == 200
    assert client.post('/api/auth/login', json={}, headers={'Origin': 'https://other.invalid'}).status_code == 403
    response = client.get('/metrics')
    assert response.status_code == 200
    assert 'status_class="2xx"} 1' in response.text
    assert 'status_class="4xx"} 1' in response.text
    assert 'duration_seconds_count 2' in response.text
    assert 'other.invalid' not in response.text
    assert '/api/auth/login' not in response.text


def test_metrics_scrapes_do_not_count_themselves(client):
    first = client.get('/metrics').text
    assert client.get('/metrics').text == first
