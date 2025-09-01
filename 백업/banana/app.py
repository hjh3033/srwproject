
import os
import google.generativeai as genai
from flask import Flask, request, jsonify, render_template
from io import BytesIO
import base64
from PIL import Image

# Configure the Gemini API key
genai.configure(api_key="AIzaSyDHF_dIMRVfDxrWwZHhTuyoF9JQiEXnJxE")

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():
    prompt = request.json.get('prompt')
    if not prompt:
        return jsonify({'error': 'Prompt is required'}), 400

    try:
        model = genai.GenerativeModel(model_name="gemini-2.5-flash-image-preview")
        response = model.generate_content(prompt)
        
        image_data = None
        text_response = None
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                image_data = part.inline_data.data
            if part.text:
                text_response = part.text

        if image_data:
            img_base64 = base64.b64encode(image_data).decode('utf-8')
            return jsonify({'image': img_base64, 'text': text_response})
        else:
            if response.prompt_feedback.block_reason:
                 return jsonify({'error': f'Image generation blocked: {response.prompt_feedback.block_reason.name}'}), 500
            
            error_message = 'Image could not be generated. The response did not contain image data.'
            if text_response:
                error_message += f' The model responded with the following text: "{text_response}"'
            return jsonify({'error': error_message}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/edit', methods=['POST'])
def edit():
    prompt = request.form.get('prompt')
    if not prompt:
        return jsonify({'error': 'Prompt is required'}), 400
    
    if 'image' not in request.files:
        return jsonify({'error': 'Image file is required'}), 400
        
    image_file = request.files['image']
    
    try:
        image = Image.open(image_file.stream)

        model = genai.GenerativeModel(model_name="gemini-2.5-flash-image-preview")
        response = model.generate_content([prompt, image])
        
        image_data = None
        text_response = None
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                image_data = part.inline_data.data
            if part.text:
                text_response = part.text

        if image_data:
            img_base64 = base64.b64encode(image_data).decode('utf-8')
            return jsonify({'image': img_base64, 'text': text_response})
        else:
            if response.prompt_feedback.block_reason:
                 return jsonify({'error': f'Image generation blocked: {response.prompt_feedback.block_reason.name}'}), 500
            
            error_message = 'Image could not be generated. The response did not contain image data.'
            if text_response:
                error_message += f' The model responded with the following text: "{text_response}"'
            return jsonify({'error': error_message}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
