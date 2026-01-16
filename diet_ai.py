
import os
from typing import List, Dict
import google.generativeai as genai
from pypdf import PdfReader
from io import BytesIO

# Configure API Key
# Using the key provided by the user
GOOGLE_API_KEY = "AIzaSyC39VN-q0ZCXOMZbjOITPGSS2kDiMY-7J8"
genai.configure(api_key=GOOGLE_API_KEY)

# Generation Config
generation_config = {
  "temperature": 0.7,
  "top_p": 0.95,
  "top_k": 40,
  "max_output_tokens": 8192,
}

# Safety Settings
safety_settings = [
  {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
  {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
  {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
  {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
]

class DietAssistant:
    def __init__(self):
        # In-memory history storage: {user_id: [history]}
        # History format: {"role": "user"|"model", "parts": [...]}
        self.histories = {}
        self.model = genai.GenerativeModel(model_name="gemini-2.5-flash", 
                                          generation_config=generation_config,
                                          safety_settings=safety_settings)

    def _extract_pdf_text(self, file_content: bytes) -> str:
        try:
            reader = PdfReader(BytesIO(file_content))
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            print(f"Error reading PDF: {e}")
            return "Error extracting text from PDF."

    def get_chat_response(self, user_id: str, message: str, pdf_file: bytes = None) -> str:
        if user_id not in self.histories:
            self.histories[user_id] = []
            # Initialize with system prompt
            system_prompt = """You are an expert AI Sports Nutritionist for 'Pratidwandhi'. 
            Your goal is to provide personalized, end-to-end diet plans for athletes.
            
            When an athlete provides their test analysis PDF or stats, analyze:
            1. Their body condition and needs based on the metrics.
            2. Their goals (inferred or stated).
            3. Any dietary restrictions (ask if not provided).
            
            Provide:
            - Calorie and macronutrient targets.
            - Meal timing recommendations around workouts.
            - Specific meal examples (Indian/Global context as appropriate).
            - Hydration strategies.
            
            Keep the tone professional, encouraging, and scientific but accessible.
            """
            self.histories[user_id].append({"role": "user", "parts": [system_prompt]})
            self.histories[user_id].append({"role": "model", "parts": ["Understood. I am ready to act as the Pratidwandhi AI Sports Nutritionist."]})

        history = self.histories[user_id]
        
        input_parts = []
        
        # Handle PDF content
        if pdf_file:
            pdf_text = self._extract_pdf_text(pdf_file)
            input_parts.append(f"Analyzing uploaded PDF report content:\n{pdf_text}\n")
            input_parts.append("Based on this report and my request below, please update my diet plan.\n")
        
        input_parts.append(message)
        
        # Send to Gemini
        # We need to reconstruct the full chat for context since we are managing history manually 
        # or use start_chat if we want Gemini to manage session, but here we can just append to history and send.
        # Actually simplest is using start_chat with history.
        
        chat = self.model.start_chat(history=history)
        
        response = chat.send_message(input_parts)
        
        # Update our local history (Gemini's chat object updates its own, but we want persistence if we were using a DB)
        # For this simple session-based in-memory, we can rely on the chat object or just update our list.
        # Let's update our list to be safe if we need to recreate the chat object (though we re-use if we could).
        # Better: Just use the chat object if we kept it alive? 
        # Since this is a REST API, we can't easily keep the chat object instance alive reliably across stateless requests unless we cache it.
        # So we reconstruct history.
        
        # history is already updated by start_chat? No, start_chat takes history.
        # We need to manually append the new turn to our storage.
        
        user_turn = {"role": "user", "parts": input_parts}
        model_turn = {"role": "model", "parts": [response.text]}
        
        self.histories[user_id].append(user_turn)
        self.histories[user_id].append(model_turn)
        
        return response.text

# Global instance
diet_assistant = DietAssistant()
