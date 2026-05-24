import os
import json
import asyncio
import logging
import random
import time
import streamlit as st
from typing import Dict, Any, List, Tuple
from groq import Groq, AsyncGroq, RateLimitError, APIStatusError

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ai_engine")

# Configuration
PROFILER_MODEL = "llama-3.1-8b-instant"
MATCHER_MODEL = "llama-3.3-70b-versatile"
SYNTHESIS_MODEL_PRIMARY = "openai/gpt-oss-120b"
SYNTHESIS_MODEL_FALLBACK = "llama-3.3-70b-versatile"

def get_api_key() -> str:
    """Safely retrieves the Groq API key from streamlit secrets or environment variables."""
    # Attempt 1: st.secrets
    try:
        if hasattr(st, "secrets") and "GROQ_API_KEY" in st.secrets:
            key = st.secrets["GROQ_API_KEY"]
            if key:
                return key
    except Exception:
        pass
    
    # Attempt 2: Environment variables
    return os.environ.get("GROQ_API_KEY", "")

# Initialize clients lazily to prevent errors if API key is not set yet
_sync_client = None
_async_client = None

def get_sync_client() -> Groq:
    global _sync_client
    if _sync_client is None:
        key = get_api_key()
        if not key:
            raise ValueError("Groq API-nyckel saknas! Vänligen konfigurera GROQ_API_KEY i st.secrets eller som en miljövariabel.")
        _sync_client = Groq(api_key=key)
    return _sync_client

def get_async_client() -> AsyncGroq:
    global _async_client
    if _async_client is None:
        key = get_api_key()
        if not key:
            raise ValueError("Groq API-nyckel saknas! Vänligen konfigurera GROQ_API_KEY i st.secrets eller som en miljövariabel.")
        _async_client = AsyncGroq(api_key=key)
    return _async_client

# Exponential backoff wrapper for synchronous completions
def call_groq_sync_with_retry(
    model: str,
    messages: List[Dict[str, str]],
    response_format: Dict[str, str] = None,
    max_retries: int = 5,
    initial_delay: float = 1.0
) -> Any:
    """Calls Groq API synchronously with exponential backoff on rate limits."""
    client = get_sync_client()
    delay = initial_delay
    
    for attempt in range(max_retries):
        try:
            logger.info(f"Sync call to {model} - Attempt {attempt + 1}")
            kwargs = {
                "model": model,
                "messages": messages,
                "temperature": 0.2,
            }
            if response_format:
                kwargs["response_format"] = response_format
                
            response = client.chat.completions.create(**kwargs)
            return response
        except RateLimitError as e:
            if attempt == max_retries - 1:
                logger.error(f"Max retries reached. RateLimitError: {e}")
                raise e
            sleep_time = delay * (1.5 + random.random())
            logger.warning(f"Rate limit hit. Retrying in {sleep_time:.2f}s...")
            time.sleep(sleep_time)
            delay *= 2
        except APIStatusError as e:
            if e.status_code == 429:
                if attempt == max_retries - 1:
                    logger.error(f"Max retries reached. API 429 Status Error: {e}")
                    raise e
                sleep_time = delay * (1.5 + random.random())
                logger.warning(f"Rate limit hit (429). Retrying in {sleep_time:.2f}s...")
                time.sleep(sleep_time)
                delay *= 2
            else:
                logger.error(f"APIStatusError {e.status_code}: {e}")
                raise e
        except Exception as e:
            # Check for generic rate limit strings if not captured by specific exceptions
            if "429" in str(e) or "rate limit" in str(e).lower():
                if attempt == max_retries - 1:
                    raise e
                sleep_time = delay * (1.5 + random.random())
                logger.warning(f"Likely rate limit hit. Retrying in {sleep_time:.2f}s...")
                time.sleep(sleep_time)
                delay *= 2
            else:
                logger.error(f"Unexpected error: {e}")
                raise e

# Exponential backoff wrapper for asynchronous completions
async def call_groq_async_with_retry(
    model: str,
    messages: List[Dict[str, str]],
    response_format: Dict[str, str] = None,
    max_retries: int = 5,
    initial_delay: float = 1.0
) -> Any:
    """Calls Groq API asynchronously with exponential backoff on rate limits."""
    async_client = get_async_client()
    delay = initial_delay
    
    for attempt in range(max_retries):
        try:
            logger.info(f"Async call to {model} - Attempt {attempt + 1}")
            kwargs = {
                "model": model,
                "messages": messages,
                "temperature": 0.2,
            }
            if response_format:
                kwargs["response_format"] = response_format
                
            response = await async_client.chat.completions.create(**kwargs)
            return response
        except RateLimitError as e:
            if attempt == max_retries - 1:
                logger.error(f"Max retries reached. RateLimitError: {e}")
                raise e
            sleep_time = delay * (1.5 + random.random())
            logger.warning(f"Rate limit hit. Retrying async in {sleep_time:.2f}s...")
            await asyncio.sleep(sleep_time)
            delay *= 2
        except APIStatusError as e:
            if e.status_code == 429:
                if attempt == max_retries - 1:
                    logger.error(f"Max retries reached. API 429 Status Error: {e}")
                    raise e
                sleep_time = delay * (1.5 + random.random())
                logger.warning(f"Rate limit hit (429). Retrying async in {sleep_time:.2f}s...")
                await asyncio.sleep(sleep_time)
                delay *= 2
            else:
                logger.error(f"APIStatusError {e.status_code}: {e}")
                raise e
        except Exception as e:
            if "429" in str(e) or "rate limit" in str(e).lower():
                if attempt == max_retries - 1:
                    raise e
                sleep_time = delay * (1.5 + random.random())
                logger.warning(f"Likely rate limit hit async. Retrying in {sleep_time:.2f}s...")
                await asyncio.sleep(sleep_time)
                delay *= 2
            else:
                logger.error(f"Unexpected error in async completions: {e}")
                raise e

# --- STEP 1: Profiler ---
def generate_user_profile(
    user_answers: Dict[str, str],
    custom_comments: Dict[str, str],
    questions_db: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Compiles the user's Likert selections and free-text comments into a cohesive,
    structured JSON ideological profile per topic.
    """
    # 1. Map questions and answers into a readable structure for the LLM
    answers_formatted = {}
    for topic, questions in questions_db.get("topics", {}).items():
        answers_formatted[topic] = []
        for q in questions:
            q_id = q["id"]
            if q_id in user_answers:
                answer = user_answers[q_id]
                comment = custom_comments.get(q_id, "").strip()
                answers_formatted[topic].append({
                    "question_text": q["question"],
                    "selected_option": answer,
                    "comment": comment if comment else "Ingen kommentar angiven."
                })
                
    # 2. Build system and user prompt for the profiler
    system_prompt = (
        "Du är en politisk analytiker och expert på svensk politik. Din uppgift är att sammanställa "
        "en väljares svar och fritextkommentarer från en valkompass till en ren, strukturerad ideologisk "
        "profil på svenska i JSON-format.\n\n"
        "Du MÅSTE svara med ett giltigt JSON-objekt som har exakt följande struktur:\n"
        "{\n"
        "  \"topics\": {\n"
        "    \"<Ämnesnamn>\": {\n"
        "      \"summary\": \"<Analys av användarens ideologiska ställningstagande inom detta ämne på svenska, baserat på svar och kommentarer.>\",\n"
        "      \"stance\": \"<Kort ståndpunkt eller etikett, t.ex. Vänster, Höger, Miljövänlig, Konservativ, Marknadsliberal, Välfärdsfokuserad>\"\n"
        "    }\n"
        "  },\n"
        "  \"overall_ideology\": \"<Kort sammanfattning av användarens övergripande politiska profil på svenska. Opartisk och saklig.>\"\n"
        "}\n\n"
        "Var extremt objektiv, saklig och formell i din ton. Svara ENBART med JSON-objektet."
    )
    
    user_prompt = (
        "Här är användarens svar och kommentarer uppdelade per ämnesområde:\n\n"
        f"{json.dumps(answers_formatted, ensure_ascii=False, indent=2)}\n\n"
        "Generera nu den strukturerade ideologiska profilen i JSON-format."
    )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    
    try:
        response = call_groq_sync_with_retry(
            model=PROFILER_MODEL,
            messages=messages,
            response_format={"type": "json_object"}
        )
        content = response.choices[0].message.content
        return json.loads(content)
    except Exception as e:
        logger.error(f"Failed to generate user profile: {e}. Falling back to default schema.")
        # Fallback profile
        return {
            "topics": {
                topic: {
                    "summary": "Kunde inte generera en detaljerad sammanfattning pga tekniskt fel. Profilen utgår från de valda Likert-svaren.",
                    "stance": "Okänd"
                } for topic in user_answers.keys()
            },
            "overall_ideology": "Analysen genomfördes men en djupare ideologisk sammanfattning kunde inte skapas pga anslutningsproblem."
        }

# --- STEP 2: Parallel Matcher (Caching-optimized) ---
async def match_single_party(
    party_id: str,
    party_info: Dict[str, Any],
    selected_topics: List[str],
    user_profile_json: str
) -> Tuple[str, Dict[str, Any]]:
    """
    Evaluates semantic compatibility for a single party based on its manifestos and user profile.
    Optimized for prompt caching by placing the static manifesto ABSOLUTELY FIRST.
    """
    party_name = party_info.get("name", party_id)
    
    # 1. Compile the manifesto segment for selected topics only
    manifesto_segments = []
    for topic in selected_topics:
        topic_text = party_info.get("topics", {}).get(topic, "")
        if topic_text:
            manifesto_segments.append(f"### Ämne: {topic}\n{topic_text}")
            
    static_manifesto = "\n\n".join(manifesto_segments)
    
    # 2. Build the prompt with strict prompt-caching layout:
    # Static content absolutely FIRST in the system message
    system_prompt = (
        f"Här är det officiella valmanifestet för {party_name} för de valda ämnesområdena:\n\n"
        f"{static_manifesto}\n\n"
        "--- SLUT PÅ VALMANIFEST ---\n\n"
        "Du är en opartisk expert på svensk politik. Din uppgift är att utvärdera matchningen "
        "mellan en väljare och partiet baserat på manifestet ovan och väljarens ideologiska profil.\n\n"
        "Du MÅSTE svara med ett giltigt JSON-objekt som har exakt följande fält:\n"
        "{\n"
        "  \"match_percentage\": <heltal mellan 0 och 100 som representerar den ideologiska matchningen och överensstämmelsen>,\n"
        "  \"justification\": \"<En kort och saklig motivering på svenska, ca 2-4 meningar, som motiverar matchningsprocenten, lyfter fram gemensamma nämnare samt pekar ut eventuella tydliga konfliktpunkter där väljaren och partiet skiljer sig.>\"\n"
        "}\n\n"
        "Krav:\n"
        "1. Matcha objektivt. Om väljarens ställningstaganden är helt motsatta partiets, ge ett lågt betyg (t.ex. under 30%). Om de överensstämmer väl, ge ett högt betyg (t.ex. över 70%).\n"
        "2. Skriv motiveringen på korrekt, saklig och formell svenska.\n"
        "3. Svara ENBART med JSON-objektet."
    )
    
    user_prompt = (
        "Här är användarens ideologiska profil i JSON-format:\n"
        f"{user_profile_json}\n\n"
        f"Gör nu matchningsanalysen för {party_name} baserat på partiets manifest."
    )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    
    try:
        response = await call_groq_async_with_retry(
            model=MATCHER_MODEL,
            messages=messages,
            response_format={"type": "json_object"}
        )
        content = response.choices[0].message.content
        return party_id, json.loads(content)
    except Exception as e:
        logger.error(f"Failed to match party {party_id}: {e}")
        return party_id, {
            "match_percentage": 50,
            "justification": f"Kunde inte beräkna en exakt matchning för {party_name} på grund av ett tillfälligt anslutningsfel."
        }

async def run_parallel_matching(
    selected_topics: List[str],
    user_profile: Dict[str, Any],
    manifestos_db: Dict[str, Any]
) -> Dict[str, Dict[str, Any]]:
    """Runs the parallel matching process for all parties concurrently."""
    user_profile_json = json.dumps(user_profile, ensure_ascii=False)
    
    tasks = []
    for party_id, party_info in manifestos_db.get("parties", {}).items():
        tasks.append(
            match_single_party(party_id, party_info, selected_topics, user_profile_json)
        )
        
    results = await asyncio.gather(*tasks)
    return {party_id: result for party_id, result in results}

# --- STEP 3: Synthesis ---
def generate_synthesis_report(
    party_matches: Dict[str, Dict[str, Any]],
    user_profile: Dict[str, Any],
    manifestos_db: Dict[str, Any]
) -> str:
    """
    Generates a comprehensive, beautifully written final report in Swedish prose,
    summarizing recommendation, ideological links, and conflict points.
    """
    # 1. Format a summary of matches for the synthesis prompt
    matches_summary = []
    for party_id, match_data in party_matches.items():
        party_name = manifestos_db.get("parties", {}).get(party_id, {}).get("name", party_id)
        score = match_data.get("match_percentage", 50)
        just = match_data.get("justification", "")
        matches_summary.append(f"- **{party_name}**: {score}% match. Motivering: {just}")
        
    summary_text = "\n".join(matches_summary)
    
    system_prompt = (
        "Du är en senior politisk analytiker och expert på svensk politik. Din uppgift är att sammanställa "
        "en sammanhängande, balanserad och djupt personlig slutrapport i löpande svensk prosa baserat på "
        "matchningsresultaten från en valkompass.\n\n"
        "Rapporten MÅSTE vara skriven i en saklig, opartisk, formell och engagerande ton på svenska.\n"
        "Den ska innehålla:\n"
        "1. En tydlig övergripande analys av användarens politiska tendenser och ideologiska tillhörighet.\n"
        "2. En diskussion kring de partier som har högst matchning, förklarat med hjälp av deras manifest och "
        "användarens prioriteringar.\n"
        "3. En nyanserad granskning av eventuella konfliktpunkter där användaren och de matchade partierna tycker olika "
        "(detta är mycket viktigt för att ge en balanserad bild).\n\n"
        "Strukturera rapporten vackert med Markdown-rubriker (t.ex. # Övergripande Analys, ## Ideologiska Kopplingar, "
        "## Potentiella Konfliktpunkter). Undvik enkla punktlistor där löpande text kan ge djupare förklaringar. "
        "Använd ett rikt och nyanserat språk. Svara enbart med markdown-texten."
    )
    
    user_prompt = (
        "Här är användarens ideologiska profil:\n"
        f"{json.dumps(user_profile, ensure_ascii=False, indent=2)}\n\n"
        "Här är matchningsresultaten för de olika partierna:\n"
        f"{summary_text}\n\n"
        "Generera nu den fullständiga slutrapporten på svenska."
    )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    
    # Try primary model, fallback to secondary if not available
    try:
        logger.info(f"Attempting synthesis with primary model: {SYNTHESIS_MODEL_PRIMARY}")
        response = call_groq_sync_with_retry(
            model=SYNTHESIS_MODEL_PRIMARY,
            messages=messages
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.warning(f"Primary synthesis model {SYNTHESIS_MODEL_PRIMARY} failed: {e}. Falling back to {SYNTHESIS_MODEL_FALLBACK}")
        try:
            response = call_groq_sync_with_retry(
                model=SYNTHESIS_MODEL_FALLBACK,
                messages=messages
            )
            return response.choices[0].message.content
        except Exception as fallback_err:
            logger.error(f"Fallback synthesis model also failed: {fallback_err}")
            return (
                "# Din Valkompass-analys\n\n"
                "Tyvärr uppstod ett tekniskt problem vid genereringen av den djupa slutrapporten. "
                "Du kan fortfarande se dina individuella partimatchningar och motiveringar nedan."
            )

# --- UNIFIED ENTRY POINT FOR THE WIZARD ---
def run_ai_pipeline(
    user_answers: Dict[str, str],
    custom_comments: Dict[str, str],
    questions_db: Dict[str, Any],
    manifestos_db: Dict[str, Any],
    selected_topics: List[str]
) -> Dict[str, Any]:
    """Runs the complete 3-step AI pipeline synchronously (bridging async tasks internally)."""
    logger.info("Starting Valkompass AI pipeline")
    
    # Step 1: Profile the user
    logger.info("Pipeline Step 1/3: Profiling user...")
    user_profile = generate_user_profile(user_answers, custom_comments, questions_db)
    
    # Step 2: Run parallel matches
    logger.info("Pipeline Step 2/3: Running parallel party matching...")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        party_matches = loop.run_until_complete(
            run_parallel_matching(selected_topics, user_profile, manifestos_db)
        )
    finally:
        loop.close()
        
    # Step 3: Synthesis report
    logger.info("Pipeline Step 3/3: Generating synthesis report...")
    synthesis_report = generate_synthesis_report(party_matches, user_profile, manifestos_db)
    
    logger.info("Valkompass AI pipeline completed successfully")
    return {
        "user_profile": user_profile,
        "party_matches": party_matches,
        "synthesis": synthesis_report
    }
