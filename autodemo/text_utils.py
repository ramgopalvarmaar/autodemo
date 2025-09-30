import re
from typing import List


def split_text_into_segments(text: str, num_segments: int) -> List[str]:
    """Splits a block of text into a specified number of segments."""
    if num_segments <= 0:
        return []
    if num_segments == 1:
        return [text]

    # Try splitting by sentences first
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    if len(sentences) >= num_segments:
        # Distribute sentences among segments
        segments = [''] * num_segments
        for i, sentence in enumerate(sentences):
            segments[i % num_segments] += (sentence + ' ').strip()
        return [s.strip() for s in segments]

    # If not enough sentences, split by words
    words = text.split()
    segments = [''] * num_segments
    words_per_segment = len(words) // num_segments
    for i in range(num_segments):
        start = i * words_per_segment
        end = (i + 1) * words_per_segment if i < num_segments - 1 else len(words)
        segments[i] = ' '.join(words[start:end])
    return segments
