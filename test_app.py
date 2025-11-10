"""
Basic tests for NGSS LTI Tool
Run with: pytest tests/test_app.py -v
"""

import pytest
import json
from app import app, score_assessment


@pytest.fixture
def client():
    """Create test client"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def test_health_check(client):
    """Test health check endpoint"""
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'


def test_index_page(client):
    """Test landing page loads"""
    response = client.get('/')
    assert response.status_code == 200
    assert b'NGSS Assessment Tool' in response.data


def test_jwks_endpoint(client):
    """Test JWKS endpoint returns valid JSON"""
    response = client.get('/jwks')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'keys' in data


def test_get_assessment_valid(client):
    """Test retrieving valid assessment"""
    response = client.get('/api/assessment/energy_collisions')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['id'] == 'energy_collisions'
    assert 'questions' in data
    assert 'dimensions' in data
    assert len(data['questions']) == 3


def test_get_assessment_invalid(client):
    """Test retrieving non-existent assessment"""
    response = client.get('/api/assessment/nonexistent')
    assert response.status_code == 404


def test_score_assessment_basic():
    """Test basic assessment scoring"""
    responses = {
        'q1': 'The kinetic energy transfers from the small ball to the large ball during collision.',
        'q2': 'System model description',
        'q3_calculation': 6.25,
        'q3_explanation': 'The total energy is conserved'
    }
    
    result = score_assessment('energy_collisions', responses)
    
    assert 'score' in result
    assert 'max_score' in result
    assert 'dimensional_scores' in result
    assert 'feedback' in result
    assert result['score'] <= result['max_score']
    assert result['score'] >= 0


def test_score_assessment_dimensions():
    """Test dimensional scoring breakdown"""
    responses = {
        'q1': 'kinetic energy transfer conservation',
        'q2': 'model',
        'q3_calculation': 6.25,
        'q3_explanation': 'conserved'
    }
    
    result = score_assessment('energy_collisions', responses)
    dims = result['dimensional_scores']
    
    assert 'sep' in dims
    assert 'dci' in dims
    assert 'ccc' in dims
    
    for dim_name, dim_data in dims.items():
        assert 'earned' in dim_data
        assert 'possible' in dim_data
        assert dim_data['earned'] <= dim_data['possible']


def test_score_assessment_empty_responses():
    """Test scoring with empty responses"""
    responses = {
        'q1': '',
        'q2': '',
        'q3_calculation': 0,
        'q3_explanation': ''
    }
    
    result = score_assessment('energy_collisions', responses)
    assert result['score'] >= 0
    assert result['score'] < result['max_score']


def test_submit_without_session(client):
    """Test submission without active LTI session"""
    response = client.post('/api/submit',
                          json={
                              'assessment_id': 'energy_collisions',
                              'responses': {},
                              'time_spent': 100
                          })
    assert response.status_code == 401


# Integration tests would require mocking LTI launch
# See pylti1p3 documentation for launch testing examples


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
