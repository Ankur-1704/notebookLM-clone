import os
from youtube_transcript_api import YouTubeTranscriptApi
from loguru import logger
from app.ingestion.pdf_parser import ParsedDocument

def extract_video_id(url: str) -> str:
    """Extracts the 11-character YouTube video ID from various URL formats."""
    if "v=" in url:
        return url.split("v=")[1].split("&")[0]
    elif "youtu.be/" in url:
        # Handles short links and list parameters
        return url.split("youtu.be/")[1].split("?")[0].split("&")[0]
    return url

def parse_youtube_url(url: str) -> ParsedDocument:
    video_id = extract_video_id(url)
    logger.info(f"Processing YouTube Video ID: {video_id}")

    try:
        transcript_data = None

        # --- STEP 1: VERSION-AWARE FETCHING ---
        # 1. Check for Modern API (v0.6.0+)
        if hasattr(YouTubeTranscriptApi, 'list_transcripts'):
            logger.info("Detected Modern API: using list_transcripts")
            cookie_path = "cookies.txt" if os.path.exists("cookies.txt") else None
            try:
                transcript_list = YouTubeTranscriptApi.list_transcripts(video_id, cookies=cookie_path)
                transcript_data = transcript_list.find_transcript(['en']).fetch()
            except Exception as e:
                logger.warning(f"Modern fetch failed, falling back to get_transcript: {e}")
                transcript_data = YouTubeTranscriptApi.get_transcript(video_id)
        
        # 2. Check for Standard API (v0.4.0+)
        elif hasattr(YouTubeTranscriptApi, 'get_transcript'):
            logger.info("Detected Standard API: using get_transcript")
            transcript_data = YouTubeTranscriptApi.get_transcript(video_id)
            
        # 3. Handle Legacy API (Your current environment state)
        else:
            logger.warning("Detected Legacy API: using instance-based fetch")
            # This fixes: "fetch() missing 1 required positional argument: 'video_id'"
            # We must create an object instance so 'self' is passed correctly.
            api_instance = YouTubeTranscriptApi() 
            transcript_data = api_instance.fetch(video_id)

        if not transcript_data:
            raise ValueError("No transcript data returned from the API.")

        # --- STEP 2: FORMAT-AGNOSTIC EXTRACTION ---
        # This handles both Dictionaries (Modern) and Snippet Objects (Legacy)
        # Fixes: 'FetchedTranscriptSnippet' object is not subscriptable
        text_parts = []
        for entry in transcript_data:
            if isinstance(entry, dict):
                # Format: {"text": "...", "start": 0.0}
                text_parts.append(entry.get("text", ""))
            else:
                # Format: Object with .text attribute
                text_parts.append(getattr(entry, "text", ""))

        full_text = " ".join(text_parts).strip()

        if not full_text:
            raise ValueError("Transcript was found but contained no text content.")

        # --- STEP 3: RETURN AS PARSED DOCUMENT ---
        return ParsedDocument(
            content=full_text,
            metadata={
                "url": url,
                "video_id": video_id,
                "source_type": "youtube",
                "filename": f"youtube_{video_id}"
            },
            source_type="youtube",
            total_pages=1,
        )

    except Exception as e:
        logger.error(f"YouTube Ingestion Error: {str(e)}")
        # Raise a ValueError so FastAPI returns a 400 with this specific message
        raise ValueError(f"YouTube Transcript Error: {str(e)}")