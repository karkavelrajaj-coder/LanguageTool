import requests
import streamlit as st
import os
from dotenv import load_dotenv
load_dotenv()

# The official LanguageTool Public API endpoint
# API_URL = "https://api.languagetool.org/v2/check"

# java -cp languagetool-server.jar org.languagetool.server.HTTPServer --port 8081 --allow-origin "*" (from Zip File)
# API_URL = "http://localhost:8081/v2/check"

# in Streamlit env file paste this -> API_URL="https://karkavelraja-languagetool.hf.space/v2/check"
API_URL = os.environ["API_URL"]

def check_text(text, lang_code):
    """
    Checks a given string for grammar and spelling errors using the LanguageTool Public API.
    Returns the matches and a corrected version of the text.
    """
    if not isinstance(text, str) or not text.strip():
        return [], text

    data = {
        'text': text,
        'language': lang_code
    }
    
    try:
        response = requests.post(API_URL, data=data)
        if response.status_code == 200:
            result = response.json()
            matches = result.get('matches', [])
            
            # Generate corrected text
            corrected_text = apply_corrections(text, matches)
            return matches, corrected_text
        else:
            st.error(f"API Error ({response.status_code}): {response.text}")
            return [], text
    except Exception as e:
        st.error(f"Connection Error: {e}")
        return [], text

def apply_corrections(text, matches):
    """
    Applies the first suggested replacement for each match.
    Matches are processed in reverse order to keep offsets valid.
    """
    # Sort matches by offset in reverse order
    sorted_matches = sorted(matches, key=lambda x: x['offset'], reverse=True)
    
    corrected_text = text
    for m in sorted_matches:
        replacements = m.get('replacements', [])
        if replacements:
            best_replacement = replacements[0].get('value')
            offset = m['offset']
            length = m['length']
            
            # Replace the error with the suggestion
            corrected_text = corrected_text[:offset] + best_replacement + corrected_text[offset+length:]
            
    return corrected_text

def format_matches(matches):
    """
    Formats the API match objects into a readable string for the UI.
    """
    if not matches:
        return "No errors found."
        
    formatted = []
    for m in matches:
        replacements = ", ".join([r.get('value') for r in m.get('replacements', [])[:3]])
        message = m.get('message')
        rule_id = m.get('rule', {}).get('id')
        context = m.get('context', {}).get('text')
        
        formatted.append(f"[{rule_id}] {message}\nSuggestion: {replacements}\nContext: '{context}'")
    
    return "\n\n".join(formatted)
