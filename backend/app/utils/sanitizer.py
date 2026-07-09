import re

def sanitize_response(text: str, max_valid_source_index: int = 0) -> str:
    """
    Sanitizes LLM outputs by removing leaked internal headers and orphaned citations.
    
    Args:
        text (str): The raw text from the LLM.
        max_valid_source_index (int): The maximum valid source index (e.g., if 3 sources, max is 3).
        
    Returns:
        str: The sanitized text.
    """
    # 1. Remove leaked prompt headers
    forbidden_headers = [
        r"(?i)\n?\*?\*?Important Facts:\*?\*?\n?",
        r"(?i)\n?\*?\*?Web Search Context:\*?\*?\n?",
        r"(?i)\n?\*?\*?User Question:\*?\*?\n?",
        r"(?i)\n?\*?\*?Memory Context:\*?\*?\n?",
        r"(?i)\n?\*?\*?Previous Context Summary:\*?\*?\n?",
        r"(?i)\n?\*?\*?Research Context:\*?\*?\n?",
        r"(?i)\n?\*?\*?Context from uploaded documents:\*?\*?\n?",
        r"(?i)\n?\*?\*?Available Sources for Citation\*?\*?\n?",
        r"(?i)\n?\*?\*?Search Results Context\*?\*?\n?",
        r"(?i)\n?\*?\*?Final Output:\*?\*?\n?"
    ]
    
    for header_pattern in forbidden_headers:
        text = re.sub(header_pattern, "\n", text)
        
    # 2. Validate and clean citations
    # Find all citations like [1], [2], [1, 2]
    def citation_replacer(match):
        citation_content = match.group(1)
        numbers = re.findall(r'\d+', citation_content)
        valid_numbers = []
        for num_str in numbers:
            num = int(num_str)
            if 1 <= num <= max_valid_source_index:
                valid_numbers.append(str(num))
        
        if valid_numbers:
            return f"[{', '.join(valid_numbers)}]"
        return "" # Remove the citation entirely if invalid

    text = re.sub(r'\[([\d,\s]+)\]', citation_replacer, text)
    
    # 3. Clean up awkward punctuation left by removed citations
    # e.g., "According to , and " -> "According to "
    text = re.sub(r'(,\s*)+', ', ', text)  # Collapse multiple commas
    text = re.sub(r',\s+and\s+,', ' and', text) # Clean up ", and ,"
    text = re.sub(r'and\s+and', 'and', text)
    text = re.sub(r'\s+,\s+', ', ', text)
    text = re.sub(r'(?i)(according to|based on)\s*(,\s*|\s*and\s*)+', r'\1 ', text)
    text = re.sub(r',\s*\.', '.', text)  # ", ." -> "."
    
    # Clean up multiple newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    return text.strip()
