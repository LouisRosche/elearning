"""
NGSS Assessment LTI 1.3 Tool
==============================
A Flask-based LTI 1.3 Advantage tool for delivering NGSS-aligned 
three-dimensional formative assessments with integrated analytics.

Based on:
- IMS Global LTI 1.3 Core Specification
- LTI Advantage Assignment and Grade Services (AGS)
- PyLTI1p3 library best practices
- NGSS three-dimensional assessment research (NRC, 2014)
"""

import os
import json
from flask import Flask, request, render_template, jsonify, session, redirect, url_for
from flask_caching import Cache
from pylti1p3.flask_adapter import FlaskOIDCLogin, FlaskMessageLaunch, FlaskRequest
from pylti1p3.tool_config import ToolConfJsonFile
from pylti1p3.grade import Grade
from pylti1p3.contrib.flask import FlaskCacheDataStorage
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_COOKIE_SECURE'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'None'

# Configure cache for LTI session data (production: use Redis/Memcached)
cache = Cache(app, config={
    'CACHE_TYPE': 'simple',  # Use 'redis' or 'memcached' in production
    'CACHE_DEFAULT_TIMEOUT': 600
})


def get_lti_config_path():
    """Get path to LTI configuration JSON file"""
    return os.path.join(app.root_path, 'configs', 'lti_config.json')


def get_launch_data_storage():
    """Initialize cache-based data storage for LTI launches"""
    return FlaskCacheDataStorage(cache)


def get_tool_conf():
    """Load LTI tool configuration"""
    return ToolConfJsonFile(get_lti_config_path())


@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    LTI 1.3 OIDC Login Initiation
    
    Implements OpenID Connect third-party initiated login flow as per
    LTI 1.3 Core Specification Section 5.1.1.
    """
    try:
        tool_conf = get_tool_conf()
        launch_data_storage = get_launch_data_storage()
        
        flask_request = FlaskRequest()
        oidc_login = FlaskOIDCLogin(
            request=flask_request,
            tool_config=tool_conf,
            launch_data_storage=launch_data_storage
        )
        
        # Get target_link_uri from session or request
        target_link_uri = request.args.get('target_link_uri') or \
                         request.form.get('target_link_uri') or \
                         url_for('launch', _external=True)
        
        logger.info(f"OIDC login initiated for target: {target_link_uri}")
        
        return oidc_login.enable_check_cookies().redirect(target_link_uri)
        
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return jsonify({'error': 'Login failed', 'detail': str(e)}), 400


@app.route('/launch', methods=['POST'])
def launch():
    """
    LTI Resource Link Launch
    
    Handles LTI launch request after OIDC authentication.
    Validates JWT, extracts user/context data, and renders assessment interface.
    
    Returns:
        Rendered HTML template with assessment content
    """
    try:
        tool_conf = get_tool_conf()
        launch_data_storage = get_launch_data_storage()
        
        flask_request = FlaskRequest()
        message_launch = FlaskMessageLaunch(
            request=flask_request,
            tool_config=tool_conf,
            launch_data_storage=launch_data_storage
        )
        
        # Validate launch and get launch data
        launch_data = message_launch.get_launch_data()
        
        # Extract user information (following privacy best practices)
        user_id = launch_data.get('sub')
        user_name = launch_data.get('name', 'Student')
        user_email = launch_data.get('email', '')
        roles = launch_data.get('https://purl.imsglobal.org/spec/lti/claim/roles', [])
        
        # Extract context information
        context = launch_data.get('https://purl.imsglobal.org/spec/lti/claim/context', {})
        context_id = context.get('id', '')
        context_title = context.get('title', 'Course')
        
        # Check if teacher/instructor role
        is_instructor = any('Instructor' in role or 'Teacher' in role for role in roles)
        
        # Store launch_id for later grade passback
        launch_id = message_launch.get_launch_id()
        session['launch_id'] = launch_id
        session['user_id'] = user_id
        session['is_instructor'] = is_instructor
        
        # Check for Assignment and Grade Services availability
        has_ags = message_launch.has_ags()
        
        logger.info(f"Launch successful - User: {user_id}, Context: {context_id}, AGS: {has_ags}")
        
        # Render appropriate interface
        if is_instructor:
            return render_template('instructor_view.html',
                                 user_name=user_name,
                                 context_title=context_title,
                                 launch_id=launch_id)
        else:
            return render_template('student_assessment.html',
                                 user_name=user_name,
                                 context_title=context_title,
                                 launch_id=launch_id,
                                 has_ags=has_ags)
                                 
    except Exception as e:
        logger.error(f"Launch error: {str(e)}")
        return jsonify({'error': 'Launch failed', 'detail': str(e)}), 400


@app.route('/api/assessment/<assessment_id>', methods=['GET'])
def get_assessment(assessment_id):
    """
    Retrieve NGSS-aligned assessment content
    
    Returns three-dimensional assessment integrating:
    - Science & Engineering Practices (SEP)
    - Disciplinary Core Ideas (DCI)
    - Crosscutting Concepts (CCC)
    
    Args:
        assessment_id: Identifier for specific assessment
        
    Returns:
        JSON with assessment structure and items
    """
    # Demo assessment - in production, retrieve from database
    assessments = {
        'energy_collisions': {
            'id': 'energy_collisions',
            'title': 'Energy Transfer in Collisions',
            'grade_level': '7-8',
            'pe_alignment': 'MS-PS3-5',  # NGSS Performance Expectation
            'phenomenon': 'Two different-sized balls collide on a track',
            'dimensions': {
                'sep': 'Analyzing and Interpreting Data',
                'dci': 'PS3.A: Definitions of Energy, PS3.C: Relationship Between Energy and Forces',
                'ccc': 'Systems and System Models, Energy and Matter'
            },
            'questions': [
                {
                    'id': 'q1',
                    'type': 'constructed_response',
                    'prompt': 'Based on the video of the collision, construct an explanation for what happens to the energy of both balls before, during, and after the collision. Use evidence from your observations.',
                    'dimensions_assessed': ['SEP: Constructing Explanations', 'DCI: PS3.A', 'CCC: Energy and Matter'],
                    'rubric_criteria': [
                        'Identifies energy types present (kinetic, potential)',
                        'Describes energy transfer during collision',
                        'Uses evidence from observations',
                        'Explains conservation of energy principle'
                    ]
                },
                {
                    'id': 'q2',
                    'type': 'model_drawing',
                    'prompt': 'Create a system model showing the energy transfers in this collision. Label all energy types and show the direction of energy flow.',
                    'dimensions_assessed': ['SEP: Developing and Using Models', 'DCI: PS3.A', 'CCC: Systems and System Models'],
                    'rubric_criteria': [
                        'Defines system boundaries clearly',
                        'Shows all relevant energy types',
                        'Indicates direction of energy transfer',
                        'Uses appropriate scientific terminology'
                    ]
                },
                {
                    'id': 'q3',
                    'type': 'data_analysis',
                    'prompt': 'Analyze the velocity data before and after collision. Calculate the total kinetic energy before and after. What pattern do you observe?',
                    'dimensions_assessed': ['SEP: Using Mathematics', 'SEP: Analyzing Data', 'DCI: PS3.A'],
                    'data': {
                        'ball1_velocity_before': 5.0,
                        'ball1_mass': 0.5,
                        'ball2_velocity_before': 0.0,
                        'ball2_mass': 0.8,
                        'ball1_velocity_after': 1.5,
                        'ball2_velocity_after': 3.2
                    },
                    'rubric_criteria': [
                        'Correctly applies kinetic energy formula (KE = 1/2mv²)',
                        'Shows calculations for all objects',
                        'Identifies pattern in total energy',
                        'Connects to energy conservation'
                    ]
                }
            ],
            'learning_supports': {
                'vocabulary': ['kinetic energy', 'potential energy', 'system', 'energy transfer', 'conservation'],
                'scaffolds': [
                    'Remember: Kinetic Energy = ½ × mass × velocity²',
                    'Consider: What happens to the total energy in a closed system?'
                ]
            }
        }
    }
    
    assessment = assessments.get(assessment_id)
    if not assessment:
        return jsonify({'error': 'Assessment not found'}), 404
        
    return jsonify(assessment)


@app.route('/api/submit', methods=['POST'])
def submit_assessment():
    """
    Handle assessment submission and score calculation
    
    Processes student responses, calculates score using three-dimensional
    rubric, and optionally sends grade to LMS via AGS.
    
    Expected JSON payload:
    {
        'assessment_id': str,
        'responses': dict,
        'time_spent': int (seconds)
    }
    """
    try:
        data = request.json
        launch_id = session.get('launch_id')
        user_id = session.get('user_id')
        
        if not launch_id or not user_id:
            return jsonify({'error': 'No active LTI session'}), 401
        
        # Extract submission data
        assessment_id = data.get('assessment_id')
        responses = data.get('responses', {})
        time_spent = data.get('time_spent', 0)
        
        # Score the assessment (implement sophisticated rubric scoring)
        score_result = score_assessment(assessment_id, responses)
        
        # Store results (in production: save to database)
        submission_record = {
            'user_id': user_id,
            'assessment_id': assessment_id,
            'responses': responses,
            'score': score_result['score'],
            'max_score': score_result['max_score'],
            'dimensional_scores': score_result['dimensional_scores'],
            'timestamp': datetime.utcnow().isoformat(),
            'time_spent': time_spent
        }
        
        logger.info(f"Assessment submitted - User: {user_id}, Score: {score_result['score']}/{score_result['max_score']}")
        
        # Send grade back to LMS if AGS available
        try:
            tool_conf = get_tool_conf()
            launch_data_storage = get_launch_data_storage()
            flask_request = FlaskRequest()
            
            message_launch = FlaskMessageLaunch.from_cache(
                launch_id,
                flask_request,
                tool_conf,
                launch_data_storage=launch_data_storage
            )
            
            if message_launch.has_ags():
                # Create Grade object (score range 0.0 to 1.0)
                grade = Grade()
                grade.set_score_given(score_result['score'])
                grade.set_score_maximum(score_result['max_score'])
                grade.set_timestamp(datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S+0000'))
                grade.set_activity_progress('Completed')
                grade.set_grading_progress('FullyGraded')
                
                # Send grade
                ags = message_launch.get_ags()
                ags.put_grade(grade)
                
                logger.info(f"Grade sent to LMS - Score: {score_result['score']}/{score_result['max_score']}")
                
        except Exception as e:
            logger.warning(f"Grade passback failed (non-critical): {str(e)}")
        
        return jsonify({
            'success': True,
            'score': score_result['score'],
            'max_score': score_result['max_score'],
            'percentage': round((score_result['score'] / score_result['max_score']) * 100, 1),
            'dimensional_scores': score_result['dimensional_scores'],
            'feedback': score_result['feedback']
        })
        
    except Exception as e:
        logger.error(f"Submission error: {str(e)}")
        return jsonify({'error': 'Submission failed', 'detail': str(e)}), 400


def score_assessment(assessment_id, responses):
    """
    Score assessment using three-dimensional rubric
    
    Implements evidence-centered design principles (NRC, 2014)
    Scores across all three NGSS dimensions with diagnostic feedback.
    
    Uses sophisticated rubric with:
    - Multiple evidence indicators per dimension
    - Partial credit scoring
    - Specific diagnostic feedback
    
    Args:
        assessment_id: Assessment identifier
        responses: Student response dictionary
        
    Returns:
        dict: Score results with dimensional breakdown and feedback
    """
    
    dimensional_scores = {
        'sep': {
            'earned': 0, 
            'possible': 12, 
            'practices_assessed': [],
            'strengths': [],
            'needs_work': []
        },
        'dci': {
            'earned': 0, 
            'possible': 8, 
            'concepts_assessed': [],
            'strengths': [],
            'needs_work': []
        },
        'ccc': {
            'earned': 0, 
            'possible': 8, 
            'crosscutting_assessed': [],
            'strengths': [],
            'needs_work': []
        }
    }
    
    feedback = []
    
    # ========== Q1: Constructed Response (SEP: Constructing Explanations) ==========
    q1_response = responses.get('q1', '').lower()
    q1_words = set(q1_response.split())
    
    # Evidence criteria with weighted scoring
    energy_terms = ['kinetic', 'potential', 'energy', 'motion', 'speed', 'velocity']
    transfer_terms = ['transfer', 'transfers', 'move', 'moves', 'flow', 'change', 'convert']
    conservation_terms = ['conserve', 'conservation', 'same', 'total', 'equal', 'constant']
    system_terms = ['system', 'before', 'after', 'during', 'collision']
    evidence_terms = ['observe', 'see', 'shows', 'demonstrates', 'evidence']
    
    # SEP: Constructing Explanations (4 points possible for Q1)
    explanation_score = 0
    
    # Criterion 1: Identifies energy types (1 point)
    if any(term in q1_response for term in energy_terms):
        explanation_score += 1
        dimensional_scores['sep']['strengths'].append("Identifies energy types")
    else:
        dimensional_scores['sep']['needs_work'].append("Identify specific energy types (kinetic, potential)")
    
    # Criterion 2: Uses evidence (1 point)
    if any(term in q1_response for term in evidence_terms):
        explanation_score += 1
        dimensional_scores['sep']['strengths'].append("Cites observational evidence")
    else:
        dimensional_scores['sep']['needs_work'].append("Reference specific observations as evidence")
    
    # Criterion 3: Describes mechanism (1 point)
    if any(term in q1_response for term in transfer_terms):
        explanation_score += 1
        dimensional_scores['sep']['strengths'].append("Explains energy transfer mechanism")
    else:
        dimensional_scores['sep']['needs_work'].append("Explain HOW energy transfers")
    
    # Criterion 4: Shows causal reasoning (1 point)
    if len(q1_response) > 100 and any(term in q1_response for term in system_terms):
        explanation_score += 1
        dimensional_scores['sep']['strengths'].append("Provides detailed explanation")
    else:
        dimensional_scores['sep']['needs_work'].append("Provide more detailed reasoning")
    
    dimensional_scores['sep']['earned'] += explanation_score
    dimensional_scores['sep']['practices_assessed'].append('Constructing Explanations')
    
    if explanation_score >= 3:
        feedback.append("✓ Strong explanatory reasoning with evidence!")
    elif explanation_score >= 2:
        feedback.append("Good start - add more specific evidence and detail")
    else:
        feedback.append("Remember to identify energy types and use observations as evidence")
    
    # DCI: Energy concepts in Q1 (2 points possible)
    dci_q1_score = 0
    
    # Criterion 1: Understands kinetic energy (1 point)
    if any(term in q1_response for term in ['kinetic', 'motion', 'moving', 'speed']):
        dci_q1_score += 1
        dimensional_scores['dci']['strengths'].append("Understands kinetic energy")
        dimensional_scores['dci']['concepts_assessed'].append('PS3.A: Kinetic Energy')
    else:
        dimensional_scores['dci']['needs_work'].append("Connect motion to kinetic energy")
    
    # Criterion 2: Recognizes conservation (1 point)
    if any(term in q1_response for term in conservation_terms):
        dci_q1_score += 1
        dimensional_scores['dci']['strengths'].append("Recognizes energy conservation")
        dimensional_scores['dci']['concepts_assessed'].append('PS3.B: Conservation of Energy')
    else:
        dimensional_scores['dci']['needs_work'].append("Consider what happens to total energy")
    
    dimensional_scores['dci']['earned'] += dci_q1_score
    
    # CCC: Energy and Matter in Q1 (2 points possible)
    ccc_q1_score = 0
    
    # Criterion 1: Tracks energy flow (1 point)
    if any(term in q1_response for term in transfer_terms):
        ccc_q1_score += 1
        dimensional_scores['ccc']['strengths'].append("Tracks energy flow")
        dimensional_scores['ccc']['crosscutting_assessed'].append('Energy and Matter')
    
    # Criterion 2: Considers system perspective (1 point)
    if any(term in q1_response for term in system_terms):
        ccc_q1_score += 1
        dimensional_scores['ccc']['strengths'].append("Uses systems thinking")
        dimensional_scores['ccc']['crosscutting_assessed'].append('Systems and System Models')
    
    dimensional_scores['ccc']['earned'] += ccc_q1_score
    
    # ========== Q2: Model Drawing (SEP: Developing Models) ==========
    q2_response = responses.get('q2', '').lower()
    
    # SEP: Developing and Using Models (4 points possible)
    model_score = 0
    
    model_terms = ['system', 'boundary', 'arrow', 'diagram', 'model', 'show']
    component_terms = ['ball', 'object', 'mass']
    energy_flow_terms = ['kinetic', 'potential', 'transfer', 'before', 'after']
    labels = ['label', 'identify', 'name', 'call']
    
    if q2_response:  # Has submission
        # Criterion 1: Defines system (1 point)
        if any(term in q2_response for term in ['system', 'boundary', 'include']):
            model_score += 1
            dimensional_scores['sep']['strengths'].append("Defines system boundaries")
        else:
            dimensional_scores['sep']['needs_work'].append("Define what's in your system")
        
        # Criterion 2: Shows components (1 point)
        if any(term in q2_response for term in component_terms):
            model_score += 1
            dimensional_scores['sep']['strengths'].append("Identifies system components")
        else:
            dimensional_scores['sep']['needs_work'].append("Show all objects in the system")
        
        # Criterion 3: Represents energy (1 point)
        if any(term in q2_response for term in energy_flow_terms):
            model_score += 1
            dimensional_scores['sep']['strengths'].append("Represents energy in model")
        else:
            dimensional_scores['sep']['needs_work'].append("Show different energy types")
        
        # Criterion 4: Uses labels/notation (1 point)
        if len(q2_response) > 50:  # Substantial description
            model_score += 1
            dimensional_scores['sep']['strengths'].append("Detailed model description")
        else:
            dimensional_scores['sep']['needs_work'].append("Add more detail to your model")
        
        feedback.append("✓ Good systems modeling attempt!")
    else:
        dimensional_scores['sep']['needs_work'].append("Create a system model diagram")
        feedback.append("Complete the model drawing to show energy flow")
    
    dimensional_scores['sep']['earned'] += model_score
    dimensional_scores['sep']['practices_assessed'].append('Developing and Using Models')
    
    # DCI & CCC points for Q2 (2 + 3 = 5 points possible)
    if q2_response:
        # Additional DCI for showing energy types (2 points)
        if any(term in q2_response for term in ['kinetic', 'potential', 'energy']):
            dimensional_scores['dci']['earned'] += 2
            dimensional_scores['dci']['strengths'].append("Shows energy forms in model")
        
        # Additional CCC for systems thinking (3 points)
        if any(term in q2_response for term in ['system', 'boundary']):
            dimensional_scores['ccc']['earned'] += 2
            dimensional_scores['ccc']['strengths'].append("Strong systems perspective")
        if any(term in q2_response for term in ['transfer', 'flow', 'move']):
            dimensional_scores['ccc']['earned'] += 1
            dimensional_scores['ccc']['strengths'].append("Shows energy flow")
    
    # ========== Q3: Data Analysis (SEP: Using Mathematics) ==========
    try:
        q3_calc = float(responses.get('q3_calculation', 0))
    except (ValueError, TypeError):
        q3_calc = 0
    
    q3_explanation = responses.get('q3_explanation', '').lower()
    
    # Calculate correct answer: KE_initial = 0.5 * 0.5 * 5^2 = 6.25 J
    correct_answer = 6.25
    tolerance = 0.5  # ±0.5 J tolerance
    
    # SEP: Using Mathematics (4 points possible)
    math_score = 0
    
    # Criterion 1: Correct formula application (2 points)
    if abs(q3_calc - correct_answer) <= tolerance:
        math_score += 2
        dimensional_scores['sep']['strengths'].append("Accurate calculation")
        feedback.append("✓ Excellent! Kinetic energy calculated correctly (6.25 J)")
    elif abs(q3_calc - correct_answer) <= 1.0:
        math_score += 1
        dimensional_scores['sep']['strengths'].append("Mostly correct calculation")
        feedback.append("Close! Check your formula: KE = ½mv²")
    else:
        dimensional_scores['sep']['needs_work'].append("Review kinetic energy formula")
        feedback.append("Remember: Kinetic Energy = ½ × mass × velocity²")
    
    # Criterion 2: Pattern identification (2 points)
    pattern_terms = ['conserve', 'same', 'equal', 'similar', 'close', 'nearly']
    if any(term in q3_explanation for term in pattern_terms):
        math_score += 2
        dimensional_scores['sep']['strengths'].append("Identifies conservation pattern")
    elif len(q3_explanation) > 20:
        math_score += 1
        dimensional_scores['sep']['needs_work'].append("Compare before/after totals")
    else:
        dimensional_scores['sep']['needs_work'].append("Describe the pattern you observe")
    
    dimensional_scores['sep']['earned'] += math_score
    dimensional_scores['sep']['practices_assessed'].append('Using Mathematics')
    dimensional_scores['sep']['practices_assessed'].append('Analyzing Data')
    
    # DCI: Energy conservation (4 points possible)
    if abs(q3_calc - correct_answer) <= tolerance:
        dimensional_scores['dci']['earned'] += 2
        dimensional_scores['dci']['concepts_assessed'].append('PS3.A: Energy Calculations')
    
    if any(term in q3_explanation for term in conservation_terms):
        dimensional_scores['dci']['earned'] += 2
        dimensional_scores['dci']['concepts_assessed'].append('PS3.B: Conservation Principle')
        dimensional_scores['dci']['strengths'].append("Understands energy conservation")
    else:
        dimensional_scores['dci']['needs_work'].append("Explain conservation of energy principle")
    
    # CCC: Patterns (3 points possible)
    if any(term in q3_explanation for term in ['pattern', 'trend', 'relationship']):
        dimensional_scores['ccc']['earned'] += 2
        dimensional_scores['ccc']['crosscutting_assessed'].append('Patterns')
        dimensional_scores['ccc']['strengths'].append("Identifies patterns in data")
    
    if any(term in q3_explanation for term in ['system', 'total', 'all']):
        dimensional_scores['ccc']['earned'] += 1
        dimensional_scores['ccc']['strengths'].append("Systems thinking in analysis")
    
    # Calculate totals
    total_score = sum(dim['earned'] for dim in dimensional_scores.values())
    max_score = sum(dim['possible'] for dim in dimensional_scores.values())
    
    # Overall performance feedback
    percentage = (total_score / max_score * 100) if max_score > 0 else 0
    
    if percentage >= 90:
        feedback.insert(0, "🌟 Outstanding three-dimensional performance!")
    elif percentage >= 80:
        feedback.insert(0, "💪 Strong understanding across all dimensions!")
    elif percentage >= 70:
        feedback.insert(0, "✓ Good work! Review feedback to strengthen your understanding.")
    elif percentage >= 60:
        feedback.insert(0, "You're on the right track. Focus on the areas needing work.")
    else:
        feedback.insert(0, "Let's review the key concepts together. Check your feedback carefully.")
    
    return {
        'score': total_score,
        'max_score': max_score,
        'percentage': round(percentage, 1),
        'dimensional_scores': dimensional_scores,
        'feedback': feedback
    }


@app.route('/api/analytics/<context_id>', methods=['GET'])
def get_analytics(context_id):
    """
    Retrieve analytics for instructors
    
    Provides aggregate and individual student performance data
    across three dimensions for instructional decision-making.
    
    Args:
        context_id: Course/context identifier
        
    Returns:
        JSON with analytics data
    """
    if not session.get('is_instructor'):
        return jsonify({'error': 'Unauthorized'}), 403
    
    # Demo analytics - in production: query from database with privacy controls
    analytics = {
        'context_id': context_id,
        'total_submissions': 24,
        'completion_rate': 0.857,
        'class_average': {
            'overall': 23.5,
            'max': 28,
            'percentage': 83.9
        },
        'dimensional_performance': {
            'sep': {
                'average': 9.2,
                'max': 12,
                'struggling_students': 3,
                'common_gaps': ['Using mathematical representations', 'Analyzing data patterns']
            },
            'dci': {
                'average': 6.8,
                'max': 8,
                'struggling_students': 5,
                'common_gaps': ['Energy conservation principle', 'Forms of energy']
            },
            'ccc': {
                'average': 7.5,
                'max': 8,
                'struggling_students': 2,
                'common_gaps': ['System boundaries']
            }
        },
        'recommended_interventions': [
            'Re-teach: Mathematical calculation of kinetic energy (5 students below proficient)',
            'Review: Energy conservation using concrete examples',
            'Small group: Data analysis practice for 3 identified students'
        ],
        'time_on_task': {
            'average_minutes': 18.5,
            'range': [8, 35]
        }
    }
    
    return jsonify(analytics)


@app.route('/jwks', methods=['GET'])
def get_jwks():
    """
    JSON Web Key Set endpoint
    
    Publishes tool's public key for platform verification
    as per LTI 1.3 security requirements.
    """
    tool_conf = get_tool_conf()
    return jsonify(tool_conf.get_jwks())


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0'
    })


@app.route('/')
def index():
    """Landing page"""
    return render_template('index.html')


if __name__ == '__main__':
    # Development server only - use production WSGI server (Gunicorn) in deployment
    app.run(host='0.0.0.0', port=9001, debug=True)
