import re


def clean_corrected_text(corrected_text):
    """
    Cleans the corrected transcription by removing code markers, fixing common issues,
    and handling potential formatting problems dynamically.
    """
    if not corrected_text or not isinstance(corrected_text, str):
        print("Error: Invalid corrected text.")
        return corrected_text

    # Step 1: Remove known code block markers and potential unwanted symbols
    cleaned_text = corrected_text.strip()

    # Remove common code block markers like ```json or ```
    cleaned_text = re.sub(r"```json", "", cleaned_text, flags=re.IGNORECASE)
    cleaned_text = re.sub(r"```", "", cleaned_text)

    # Step 2: Ensure the JSON content is within curly braces and trim any extra data
    # For instance, if there's text before or after the JSON block, remove it
    start_idx = cleaned_text.find("{")
    end_idx = cleaned_text.rfind("}")

    if start_idx != -1 and end_idx != -1:
        cleaned_text = cleaned_text[start_idx : end_idx + 1]
    else:
        print("Error: Could not find valid JSON structure in the corrected text.")

    # Step 3: Return the cleaned text
    return cleaned_text
