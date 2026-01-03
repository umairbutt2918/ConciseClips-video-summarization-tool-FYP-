import os
import json
import uuid
from typing import List, Dict
from datetime import datetime
import logging

try:
    import torch
except ImportError:
    torch = None

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# Try to import transformers
try:
    from transformers import AutoModelForCausalLM, AutoTokenizer
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logger.warning("transformers not installed. Install with: pip install transformers")

# Try to import accelerate
try:
    import accelerate
    ACCELERATE_AVAILABLE = True
except ImportError:
    ACCELERATE_AVAILABLE = False
    logger.warning("accelerate not installed. Install with: pip install 'accelerate>=0.26.0' for GPU support")

# Model configuration
MODEL_NAME = os.environ.get('QWEN_MODEL_NAME', 'Qwen/Qwen2.5-3B-Instruct')

# Global model and tokenizer instances (loaded once)
_qwen_model = None
_qwen_tokenizer = None

def load_qwen_model():
    """Load the Qwen model (singleton pattern)"""
    global _qwen_model, _qwen_tokenizer
    if _qwen_model is None or _qwen_tokenizer is None:
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("transformers is not installed. Install with: pip install transformers")
        
        logger.info(f"Loading Qwen model: {MODEL_NAME}...")
        
        # Determine device and loading strategy
        use_gpu = False
        device = "cpu"
        if torch is not None and hasattr(torch, "cuda") and torch.cuda.is_available():
            use_gpu = True
            device = "cuda"
            logger.info(f"CUDA available - will use GPU for inference")
        else:
            logger.info("CUDA not available - will use CPU for inference")
        
        try:
            # Try to use device_map="auto" if accelerate is available (preferred for GPU)
            if ACCELERATE_AVAILABLE and use_gpu:
                logger.info("Using accelerate with device_map='auto' for optimal GPU usage")
                _qwen_model = AutoModelForCausalLM.from_pretrained(
                    MODEL_NAME,
                    torch_dtype=torch.float16,  # Use FP16 for speed
                    device_map="auto",
                    low_cpu_mem_usage=True
                )
                logger.info(f"Qwen model loaded with device_map='auto' (dtype=float16)")
            else:
                # Fall back to manual device placement
                logger.info("Accelerate not available or CPU mode - using manual device placement")
                if use_gpu:
                    logger.warning("For better GPU performance, install accelerate: pip install 'accelerate>=0.26.0'")
                
                _qwen_model = AutoModelForCausalLM.from_pretrained(
                    MODEL_NAME,
                    torch_dtype=torch.float16 if use_gpu else torch.float32,
                    low_cpu_mem_usage=True
                )
                # Manually move model to device
                _qwen_model = _qwen_model.to(device)
                logger.info(f"Qwen model loaded and moved to {device}")
            
            _qwen_tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
            
            # CRITICAL: Set padding token to avoid warnings and improve speed
            if _qwen_tokenizer.pad_token is None:
                _qwen_tokenizer.pad_token = _qwen_tokenizer.eos_token
            
            # Enable eval mode for inference (disables dropout, etc.)
            _qwen_model.eval()
            
            logger.info(f"Qwen model and tokenizer loaded successfully")
            
        except Exception as e:
            error_msg = str(e)
            if "accelerate" in error_msg.lower() or "device_map" in error_msg.lower():
                logger.error(f"Error loading Qwen model: {error_msg}")
                logger.error("Please install accelerate: pip install 'accelerate>=0.26.0'")
                raise ImportError(
                    "Accelerate is required for device_map='auto'. "
                    "Install with: pip install 'accelerate>=0.26.0'"
                )
            else:
                logger.error(f"Error loading Qwen model: {error_msg}")
                raise
    
    return _qwen_model, _qwen_tokenizer

def generate_quiz_with_llama(
    transcription_text: str,
    num_questions: int,
    include_mcq: bool = True,
    include_true_false: bool = True,
    progress_callback=None
) -> List[Dict]:
    """
    Generate quiz questions using Qwen model
    
    Args:
        transcription_text (str): The text content to generate questions from
        num_questions (int): Number of questions to generate
        include_mcq (bool): Whether to include multiple choice questions
        include_true_false (bool): Whether to include true/false questions
        progress_callback: Optional callback function(percent, message)
    
    Returns:
        list: List of question dictionaries
    """
    
    # Load model
    model, tokenizer = load_qwen_model()
    
    if progress_callback:
        progress_callback(10, "Initializing quiz generation...")
    
    logger.info("Generating quiz with Qwen model...")
    
    # Trim excessively long inputs - REDUCED for faster processing
    trimmed_text = transcription_text.strip()
    MAX_CHARS = 2000  # REDUCED from 4000 - shorter input = faster generation
    if len(trimmed_text) > MAX_CHARS:
        trimmed_text = trimmed_text[:MAX_CHARS]
        logger.info(f"Trimmed input from {len(transcription_text)} to {MAX_CHARS} characters")
    
    # Build question types list
    question_types = []
    if include_mcq:
        question_types.append("MCQ")
    if include_true_false:
        question_types.append("True/False")
    
    if not question_types:
        raise ValueError("At least one question type must be selected")
    
    types_str = " and ".join(question_types)
    
    if progress_callback:
        progress_callback(30, "Generating questions with AI model...")
    
    # IMPROVED PROMPT - clearer instructions about correct answers
    prompt = f"""Generate {num_questions} quiz questions ({types_str}) based on this transcript:

{trimmed_text}

Return ONLY valid JSON in this exact format:

{{
  "questions": [
    {{
      "type": "mcq",
      "question": "What is the capital of France?",
      "options": ["A: London", "B: Paris", "C: Berlin", "D: Madrid"],
      "correct_answer": "B"
    }},
    {{
      "type": "true_false",
      "question": "The Earth is flat.",
      "correct_answer": "False"
    }}
  ]
}}

CRITICAL RULES:
1. Generate exactly {num_questions} questions from the transcript content
2. For MCQ questions:
   - Provide 4 options labeled A, B, C, D
   - Make sure options are diverse and only ONE is correct
   - Set "correct_answer" to ONLY the letter (A, B, C, or D) of the correct option
   - Vary which option is correct (don't make them all A or B)
3. For True/False questions:
   - Set "correct_answer" to either "True" or "False"
   - Make sure the statement is factually accurate based on the transcript
4. Questions must test understanding of the actual transcript content
5. Return ONLY the JSON object, no explanations or markdown"""

    messages = [
        {"role": "system", "content": "You are a quiz generator. Generate educational quiz questions in JSON format with varied correct answers. Always return only valid JSON."},
        {"role": "user", "content": prompt}
    ]
    
    try:
        # Apply chat template
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )
        
        model_inputs = tokenizer([text], return_tensors="pt").to(model.device)
        
        if progress_callback:
            progress_callback(50, "Running model inference...")
        
        # OPTIMIZED GENERATION PARAMETERS for SPEED
        with torch.no_grad():  # Disable gradient computation for faster inference
            generated_ids = model.generate(
                **model_inputs,
                max_new_tokens=512,  # Increased slightly to ensure complete responses
                temperature=0.7,  # Increased for more variety in correct answers
                do_sample=True,  # Enable sampling for variety
                top_p=0.9,  # Nucleus sampling
                num_beams=1,  # No beam search = much faster
                use_cache=True,  # Enable KV cache
                pad_token_id=tokenizer.pad_token_id,
                eos_token_id=tokenizer.eos_token_id,
                repetition_penalty=1.2  # Prevent repetitive patterns
            )
        
        # Extract only the new tokens
        generated_ids = [
            output_ids[len(input_ids):] for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)
        ]
        
        response = tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0]
        
        if progress_callback:
            progress_callback(70, "Processing AI response...")
        
        # Clean the response
        response = response.strip()
        if response.startswith("```json"):
            response = response.replace("```json", "").replace("```", "").strip()
        elif response.startswith("```"):
            response = response.replace("```", "").strip()
        
        # Parse the JSON response
        try:
            quiz_data = json.loads(response)
        except json.JSONDecodeError as e:
            # Try to extract JSON from response if it's wrapped in text
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                extracted_json = response[json_start:json_end]
                quiz_data = json.loads(extracted_json)
            else:
                logger.error(f"JSON parse error: {e}")
                logger.error(f"Response preview (first 500 chars): {response[:500]}")
                raise Exception(f"Failed to parse JSON response: {str(e)}")
        
        # Extract questions from the response
        if isinstance(quiz_data, dict) and "questions" in quiz_data:
            questions = quiz_data["questions"]
        elif isinstance(quiz_data, list):
            questions = quiz_data
        else:
            raise Exception("Invalid JSON structure: expected 'questions' array or array of questions")
        
        if progress_callback:
            progress_callback(80, f"Validating {len(questions)} questions...")
        
        # Validate and format questions
        formatted_questions = []
        for i, q in enumerate(questions, 1):
            formatted_q = {
                "id": q.get("id", f"q{i}"),
                "type": q.get("type", "mcq").lower(),
                "question": q.get("question", ""),
                "correct_answer": q.get("correct_answer", "")
            }
            
            # Validate question type
            if formatted_q["type"] not in ["mcq", "true_false"]:
                logger.warning(f"Invalid question type {formatted_q['type']}, defaulting to mcq")
                formatted_q["type"] = "mcq"
            
            if formatted_q["type"] == "mcq":
                options = q.get("options", [])
                # Ensure options are strings
                normalized_options = []
                for idx, opt in enumerate(options):
                    if isinstance(opt, dict):
                        opt_text = opt.get("text", str(opt))
                    else:
                        opt_text = str(opt)
                    # Ensure format "A: option"
                    if not opt_text.startswith(chr(65 + idx) + ":"):
                        normalized_options.append(f"{chr(65 + idx)}: {opt_text}")
                    else:
                        normalized_options.append(opt_text)
                
                if len(normalized_options) != 4:
                    logger.warning(f"Question {formatted_q['id']} has {len(normalized_options)} options, expected 4")
                    # Pad with dummy options if needed
                    while len(normalized_options) < 4:
                        letter = chr(65 + len(normalized_options))
                        normalized_options.append(f"{letter}: Option {letter}")
                
                formatted_q["options"] = normalized_options[:4]  # Ensure exactly 4 options
                
                # Process correct answer for MCQ - IMPROVED LOGIC
                correct_ans = str(formatted_q["correct_answer"]).strip().upper()
                
                # Extract just the letter if it's in format "A: TEXT" or "A"
                if ":" in correct_ans:
                    correct_ans = correct_ans.split(":")[0].strip()
                
                # Validate it's a valid option letter
                if correct_ans not in ["A", "B", "C", "D"]:
                    logger.warning(f"Invalid MCQ correct answer '{formatted_q['correct_answer']}' for question {formatted_q['id']}, defaulting to A")
                    correct_ans = "A"
                
                formatted_q["correct_answer"] = correct_ans
                
                logger.info(f"Question {formatted_q['id']}: correct_answer = {correct_ans}")
                
            elif formatted_q["type"] == "true_false":
                # Normalize correct answer for True/False
                answer = str(formatted_q["correct_answer"]).strip()
                if answer.lower() in ["true", "t", "1", "yes"]:
                    formatted_q["correct_answer"] = "True"
                elif answer.lower() in ["false", "f", "0", "no"]:
                    formatted_q["correct_answer"] = "False"
                else:
                    logger.warning(f"Invalid true/false answer: {answer}, defaulting to True")
                    formatted_q["correct_answer"] = "True"
                # Add standard options for true/false
                formatted_q["options"] = ["A: True", "B: False"]
                
                logger.info(f"Question {formatted_q['id']}: correct_answer = {formatted_q['correct_answer']}")
            
            formatted_questions.append(formatted_q)
        
        # Limit to requested number of questions
        if len(formatted_questions) > num_questions:
            logger.info(f"Generated {len(formatted_questions)} questions, limiting to {num_questions} as requested")
            formatted_questions = formatted_questions[:num_questions]
        elif len(formatted_questions) < num_questions:
            logger.warning(f"Generated only {len(formatted_questions)} questions, requested {num_questions}")
        
        if progress_callback:
            progress_callback(100, "Quiz generation complete!")
        
        logger.info(f"Returning {len(formatted_questions)} quiz questions")
        
        # Log distribution of correct answers for debugging
        mcq_answers = [q["correct_answer"] for q in formatted_questions if q["type"] == "mcq"]
        tf_answers = [q["correct_answer"] for q in formatted_questions if q["type"] == "true_false"]
        if mcq_answers:
            logger.info(f"MCQ correct answers distribution: {dict((x, mcq_answers.count(x)) for x in set(mcq_answers))}")
        if tf_answers:
            logger.info(f"True/False correct answers distribution: {dict((x, tf_answers.count(x)) for x in set(tf_answers))}")
        
        return formatted_questions
        
    except json.JSONDecodeError as e:
        error_msg = str(e)
        logger.error(f"Error parsing JSON response: {error_msg}")
        if 'response' in locals():
            logger.error(f"Response preview (first 500 chars): {response[:500]}")
        raise Exception(f"Failed to parse quiz questions from model response: {error_msg}")
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Error generating quiz: {error_msg}")
        raise Exception(f"Error generating quiz: {error_msg}")

# Alias for backward compatibility - app.py imports this name
generate_quiz_with_openai = generate_quiz_with_llama

# Export model variable for warmup endpoint
_llama_model = None  # Keep for compatibility, but Qwen model is used instead