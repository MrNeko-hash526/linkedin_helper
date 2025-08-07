import os
from flask import Flask, redirect, request, render_template, url_for
import requests
from dotenv import load_dotenv

load_dotenv()  # Loads .env file variables into environment

app = Flask(__name__)

CLIENT_ID = os.getenv('LINKEDIN_CLIENT_ID')
CLIENT_SECRET = os.getenv('LINKEDIN_CLIENT_SECRET')
REDIRECT_URI = os.getenv('REDIRECT_URI')
SCOPE = 'r_liteprofile r_emailaddress r_skill'


@app.route('/')
def home():
    # Show login page with login button
    return render_template('login.html')


@app.route('/linkedin/login')
def linkedin_login():
    print(f"[DEBUG] REDIRECT_URI: {REDIRECT_URI}")
    auth_url = (
        'https://www.linkedin.com/oauth/v2/authorization'
        '?response_type=code'
        f'&client_id={CLIENT_ID}'
        f'&redirect_uri={REDIRECT_URI}'
        f'&scope={SCOPE.replace(" ", "%20")}'
    )
    print(f"[DEBUG] LinkedIn Auth URL: {auth_url}")
    return redirect(auth_url)


@app.route('/linkedin/callback')
def linkedin_callback():
    code = request.args.get('code')
    if not code:
        return 'Error: Missing authorization code', 400

    # Exchange authorization code for access token
    token_url = 'https://www.linkedin.com/oauth/v2/token'
    token_data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': REDIRECT_URI,
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
    }
    token_headers = {'Content-Type': 'application/x-www-form-urlencoded'}
    token_response = requests.post(token_url, data=token_data, headers=token_headers)
    token_json = token_response.json()
    access_token = token_json.get('access_token')

    if not access_token:
        return f"Error fetching access token: {token_json}", 400

    # Fetch basic profile info
    profile_url = 'https://api.linkedin.com/v2/me'
    email_url = 'https://api.linkedin.com/v2/emailAddress?q=members&projection=(elements*(handle~))'
    skills_url = 'https://api.linkedin.com/v2/skills'
    headers = {'Authorization': f'Bearer {access_token}'}

    profile_response = requests.get(profile_url, headers=headers)
    email_response = requests.get(email_url, headers=headers)

    # Try to fetch skills (may fail if not authorized)
    skills_response = requests.get(skills_url, headers=headers)
    skills_data = []
    if skills_response.status_code == 200:
        try:
            skills_json = skills_response.json()
            # The structure may vary; adjust as needed
            if 'elements' in skills_json:
                skills_data = [s.get('name', {}).get('localized', {}).get('en_US', '') for s in skills_json['elements']]
        except Exception:
            skills_data = []

    if profile_response.status_code != 200 or email_response.status_code != 200:
        return "Error fetching LinkedIn data", 400

    profile_data = profile_response.json()
    email_data = email_response.json()

    email_address = email_data.get('elements', [{}])[0].get('handle~', {}).get('emailAddress', 'Not available')

    # Render profile.html with user data and skills
    return render_template('profile.html', profile=profile_data, email=email_address, skills=skills_data)


if __name__ == '__main__':
    app.run(debug=True)
