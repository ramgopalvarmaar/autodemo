# Video Demo Improvements - Subtitle Timing & Narration

## Problem Summary
The original implementation had several issues that made the final videos look unprofessional:

1. **Subtitles were too lengthy**: Entire paragraphs (2-3 sentences) appeared at once
2. **Subtitles appeared too early**: Timing was off, appearing before narration started
3. **Narration was verbose**: GenAI was generating 120-160 word paragraphs
4. **Poor sync**: Actions, subtitles, and voice were not well synchronized

## Solutions Implemented

### 1. Improved GenAI Prompts (`autodemo/gemini.py`)

**Changes:**
- Reduced narration length from 120-160 words to **60-90 words total**
- Changed paragraph length from long descriptions to **15-30 words max (1-2 short sentences)**
- Added emphasis on **conversational, spoken-style** language
- Instructed AI to be "direct and clear, like a professional demo presenter speaking live"

**Impact:** 
- Future videos will have shorter, more natural narration
- Better pacing that matches professional demo videos
- Less cognitive load on viewers

### 2. Enhanced Subtitle Generation (`autodemo/compose.py`)

**Changes:**
- Completely rewrote `write_srt_for_chapterized_audio()` function
- Added `_split_into_sentences()` helper function
- Now breaks each paragraph into **individual sentences**
- Distributes timing proportionally based on sentence length
- Added **200ms delay** before subtitle appears to match speech timing
- Enforces **minimum 1.5 second display time** per subtitle for readability

**Impact:**
- Subtitles now appear sentence by sentence
- Progressive display creates professional look
- Better synchronization with narrator's speech
- More readable and less overwhelming for viewers

### 3. Refined Subtitle Styling (`autodemo/compose.py`)

**Changes:**
- Reduced font size from 32 to **28** for better readability
- Tighter letter spacing (0.3 instead of 0.5)
- Thicker outline (2 instead of 1) for better contrast
- More prominent shadow (2 instead of 1.5)
- Increased margins (60px horizontal, 70px vertical)

**Impact:**
- Cleaner, more professional appearance
- Better readability without being intrusive
- Subtitles stay above UI elements

## How to Use

### For New Videos
Simply upload a new video. The improved prompts and subtitle generation will automatically apply:

```bash
# Web interface
# Upload video through the web UI at http://localhost:3000

# Or via CLI
python -m autodemo analyze-video --video input.mp4 --out output_dir --model gemini-2.5-pro
```

### For Existing Jobs (Recompose)
To regenerate an existing job with the new subtitle improvements:

```bash
cd /Users/rrajen5/Documents/demo-ai
python3 recompose.py <job_id>
```

This will:
1. Use existing `steps.json` and `narration.txt`
2. Regenerate audio with chapter breaks
3. Create new sentence-level subtitles
4. Recompose the final video

**Note:** Recomposing uses existing narration text, so the narration will still be verbose. Only NEW videos will have the improved shorter narration from the updated GenAI prompts.

## Expected Results

### Before
- ❌ Subtitles showed 2-3 sentences at once (e.g., 40+ second display)
- ❌ Appeared too early, before narrator started speaking
- ❌ Verbose 120-160 word narration per segment
- ❌ Difficult to follow, overwhelming text

### After  
- ✅ Subtitles show one sentence at a time
- ✅ Appear 200ms after segment starts (matches speech)
- ✅ Concise 60-90 word narration (for NEW videos)
- ✅ Each subtitle displays 1.5-20 seconds based on content
- ✅ Professional appearance matching commercial demo videos

## Technical Details

### Subtitle Timing Logic
```
For each timeline segment:
  1. Break narration paragraph into sentences
  2. Calculate total characters across sentences
  3. Distribute segment duration proportionally by character count
  4. Ensure minimum 1.5s display per sentence
  5. Add 200ms delay before subtitle appears
  6. Extend last sentence to match audio end time
```

### File Structure
```
jobs/<job_id>/
  ├── input.mp4              # Original recording
  ├── with_intro.mp4         # With intro added
  ├── aligned.mp4            # Video aligned to audio timing
  ├── narration.txt          # AI-generated narration
  ├── narration.wav          # TTS audio with chapter breaks
  ├── steps.json             # Timeline and metadata
  ├── captions.srt           # Generated subtitles (sentence-level)
  └── demo.mp4               # Final output with subtitles
```

## Testing

The improvements were tested on job `1e08c3b6-4390-48dc-a9d7-fece85961d11`:
- ✅ Subtitles now appear progressively sentence by sentence
- ✅ Timing is synchronized with audio segments
- ✅ 200ms delay prevents premature display
- ✅ Professional styling with better readability

## Future Enhancements (Optional)

1. **Word-level timing**: Use speech recognition to get precise word timestamps
2. **Adaptive font size**: Adjust based on sentence length
3. **Multi-line support**: Break very long sentences across 2 lines
4. **Highlight current word**: Add karaoke-style highlighting
5. **Custom styling API**: Allow users to customize subtitle appearance
