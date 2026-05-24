import streamlit as st
import os
import time
import random
from data_loader import load_questions, load_manifestos
from ai_engine import run_ai_pipeline, get_api_key

# Page Configuration
st.set_page_config(
    page_title="Valkompass AI - Din Personliga Valsimulator",
    page_icon="🇸🇪",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Core Design System (Custom CSS)
def inject_custom_styles():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=Inter:wght@300;400;500;600&display=swap');
        
        /* Apply fonts */
        html, body, [class*="css"], .stMarkdown {
            font-family: 'Inter', sans-serif;
        }
        h1, h2, h3, h4, h5, h6 {
            font-family: 'Outfit', sans-serif;
            font-weight: 700;
            color: #1E293B;
        }
        
        /* Sleek Background Gradient Header */
        .header-container {
            background: linear-gradient(135deg, #1E3A8A 0%, #3B82F6 100%);
            padding: 2.5rem;
            border-radius: 16px;
            color: white;
            text-align: center;
            margin-bottom: 2rem;
            box-shadow: 0 10px 25px -5px rgba(59, 130, 246, 0.3);
        }
        .header-title {
            font-size: 2.8rem !important;
            font-weight: 800 !important;
            color: white !important;
            margin-bottom: 0.5rem;
            text-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .header-subtitle {
            font-size: 1.2rem;
            color: #E2E8F0;
            font-weight: 300;
        }
        
        /* Wizard Progress Bar */
        .step-container {
            display: flex;
            justify-content: space-between;
            margin-bottom: 2.5rem;
            padding: 0 1rem;
        }
        .step-item {
            flex: 1;
            text-align: center;
            padding: 10px;
            border-bottom: 4px solid #E2E8F0;
            font-family: 'Outfit', sans-serif;
            font-weight: 600;
            color: #94A3B8;
            transition: all 0.3s ease;
        }
        .step-item.active {
            border-bottom: 4px solid #3B82F6;
            color: #1E3A8A;
        }
        .step-item.completed {
            border-bottom: 4px solid #10B981;
            color: #10B981;
        }
        
        /* Glassmorphism Cards */
        .card {
            background: rgba(255, 255, 255, 0.85);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(226, 232, 240, 0.8);
            border-radius: 16px;
            padding: 2rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .card:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.05), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        }
        
        /* Custom Party Result Row */
        .party-card {
            background: white;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 1.25rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.02);
            transition: all 0.25s ease;
        }
        .party-card:hover {
            border-color: #3B82F6;
            box-shadow: 0 10px 15px -3px rgba(59, 130, 246, 0.08);
        }
        
        /* Styled Buttons - Main App */
        .stButton>button {
            border-radius: 9999px !important;
            padding: 0.6rem 2rem !important;
            font-family: 'Outfit', sans-serif !important;
            font-weight: 600 !important;
            transition: all 0.2s ease !important;
        }
        .stButton>button:hover {
            transform: scale(1.02);
        }
        
        /* Specific CSS grid styling for Topic Card Buttons inside columns */
        div[data-testid="column"] button {
            height: 180px !important;
            border-radius: 16px !important;
            font-family: 'Outfit', sans-serif !important;
            font-size: 1.15rem !important;
            font-weight: 700 !important;
            white-space: pre-wrap !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            align-items: center !important;
            text-align: center !important;
            transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
            line-height: 1.4 !important;
            margin-bottom: 1.5rem !important;
        }
        
        /* Inactive card button (Secondary) */
        div[data-testid="column"] button[kind="secondary"] {
            background: rgba(255, 255, 255, 0.9) !important;
            border: 2px solid #E2E8F0 !important;
            color: #334155 !important;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05) !important;
        }
        div[data-testid="column"] button[kind="secondary"]:hover {
            border-color: #3B82F6 !important;
            color: #3B82F6 !important;
            transform: translateY(-4px) !important;
            box-shadow: 0 10px 15px -3px rgba(59, 130, 246, 0.15) !important;
        }
        
        /* Active selected card button (Primary) */
        div[data-testid="column"] button[kind="primary"] {
            background: linear-gradient(135deg, #10B981 0%, #059669 100%) !important;
            border: 2px solid #10B981 !important;
            color: white !important;
            box-shadow: 0 10px 15px -3px rgba(16, 185, 129, 0.3) !important;
            transform: translateY(-4px) !important;
        }
        div[data-testid="column"] button[kind="primary"]:hover {
            background: linear-gradient(135deg, #059669 0%, #047857 100%) !important;
            border-color: #047857 !important;
            transform: translateY(-6px) !important;
            box-shadow: 0 12px 20px -3px rgba(16, 185, 129, 0.4) !important;
        }
        
        /* Custom Badge */
        .badge {
            background-color: #EFF6FF;
            color: #1E40AF;
            padding: 4px 12px;
            border-radius: 9999px;
            font-size: 0.85rem;
            font-weight: 600;
            border: 1px solid #DBEAFE;
            display: inline-block;
            margin-bottom: 0.5rem;
        }
        
        /* Progress alignment */
        .stProgress > div > div > div > div {
            background: linear-gradient(90deg, #3B82F6 0%, #10B981 100%) !important;
        }
        
        </style>
    """, unsafe_allow_html=True)

# Initialize Session State
def init_session_state():
    if "current_step" not in st.session_state:
        st.session_state.current_step = 1
    if "selected_topics" not in st.session_state:
        st.session_state.selected_topics = []
    if "user_answers" not in st.session_state:
        st.session_state.user_answers = {}
    if "custom_comments" not in st.session_state:
        st.session_state.custom_comments = {}
    if "results" not in st.session_state:
        st.session_state.results = None
    if "temp_api_key" not in st.session_state:
        st.session_state.temp_api_key = ""
    if "active_questions" not in st.session_state:
        st.session_state.active_questions = []

# Main Application Logic
def main():
    inject_custom_styles()
    init_session_state()
    
    # 1. Header Banner
    st.markdown("""
        <div class="header-container">
            <div class="header-title">Valkompass AI</div>
            <div class="header-subtitle">Få en djupt personlig och semantiskt analyserad partimatchning driven av Llama 3 & AI-insikter</div>
        </div>
    """, unsafe_allow_html=True)
    
    # Check if Groq API Key is available
    api_key_set = bool(get_api_key() or st.session_state.temp_api_key)
    
    if not api_key_set:
        st.info("👋 Välkommen! För att köra AI-matchningen krävs en Groq API-nyckel. Du kan ange den tillfälligt nedan.")
        temp_key = st.text_input("Mata in din Groq API-nyckel:", type="password")
        if temp_key:
            st.session_state.temp_api_key = temp_key
            st.rerun()
        st.markdown("""
            > [!TIP]
            > Du kan skaffa en kostnadsfri eller betald API-nyckel på [Groq Console](https://console.groq.com/). 
            > Alternativt kan du sätta miljövariabeln `GROQ_API_KEY` eller lägga till den i `.streamlit/secrets.toml`.
        """)
        return
        
    # Ensure temporary key is injected into env if it was supplied via UI
    if st.session_state.temp_api_key and not os.environ.get("GROQ_API_KEY"):
        os.environ["GROQ_API_KEY"] = st.session_state.temp_api_key

    # Load databases
    try:
        questions_db = load_questions()
        manifestos_db = load_manifestos()
    except Exception as e:
        st.error(f"Ett kritiskt fel uppstod när databaserna skulle läsas in: {e}")
        return

    # Render Progress Wizard
    step1_class = "completed" if st.session_state.current_step > 1 else ("active" if st.session_state.current_step == 1 else "")
    step2_class = "completed" if st.session_state.current_step > 2 else ("active" if st.session_state.current_step == 2 else "")
    step3_class = "completed" if st.session_state.current_step > 3 else ("active" if st.session_state.current_step == 3 else "")
    step4_class = "active" if st.session_state.current_step == 4 else ""
    
    st.markdown(f"""
        <div class="step-container">
            <div class="step-item {step1_class}">Steg 1: Välj Ämnen</div>
            <div class="step-item {step2_class}">Steg 2: Besvara Frågor</div>
            <div class="step-item {step3_class}">Steg 3: Analyserar</div>
            <div class="step-item {step4_class}">Steg 4: Resultat</div>
        </div>
    """, unsafe_allow_html=True)

    # --- STEP 1: TOPIC SELECTION ---
    if st.session_state.current_step == 1:
        st.subheader("Välj dina politiska intresseområden")
        st.write("Klicka på de områden du vill fokusera på. Hela rutan är klickbar och ändrar färg när den är vald. Du måste välja minst ett ämne.")
        
        available_topics = list(questions_db.get("topics", {}).keys())
        
        if not available_topics:
            st.warning("Inga ämnen hittades i databasen `questions.json`.")
            return
            
        # Figures / Icons for the 8 topics
        topic_icons = {
            "Ekonomi": "💼",
            "Miljö": "🌱",
            "Lag och ordning": "⚖️",
            "Välfärd och skola": "🏫",
            "Sjukvård": "🏥",
            "Migration och integration": "🌍",
            "Arbetsmarknad": "🛠️",
            "Utrikespolitik och försvar": "🛡️"
        }
        
        # Render a beautiful 2x4 grid layout for the 8 topics
        row1_topics = available_topics[:4]
        row2_topics = available_topics[4:]
        
        # Row 1 columns
        cols1 = st.columns(4)
        for i, topic in enumerate(row1_topics):
            with cols1[i]:
                is_selected = topic in st.session_state.selected_topics
                icon = topic_icons.get(topic, "📌")
                
                # Dynamic labels for cards
                if is_selected:
                    label = f"✅  {icon}\n\n{topic}\n\n(Vald!)"
                else:
                    label = f"{icon}\n\n{topic}\n\n(Klicka för att välja)"
                
                # st.button triggers state change and rerun
                if st.button(label, key=f"btn_topic_{topic}", use_container_width=True, type="primary" if is_selected else "secondary"):
                    if topic in st.session_state.selected_topics:
                        st.session_state.selected_topics.remove(topic)
                    else:
                        st.session_state.selected_topics.append(topic)
                    st.rerun()
                    
        # Row 2 columns
        cols2 = st.columns(4)
        for i, topic in enumerate(row2_topics):
            with cols2[i]:
                is_selected = topic in st.session_state.selected_topics
                icon = topic_icons.get(topic, "📌")
                
                # Dynamic labels for cards
                if is_selected:
                    label = f"✅  {icon}\n\n{topic}\n\n(Vald!)"
                else:
                    label = f"{icon}\n\n{topic}\n\n(Klicka för att välja)"
                
                # st.button triggers state change and rerun
                if st.button(label, key=f"btn_topic_{topic}", use_container_width=True, type="primary" if is_selected else "secondary"):
                    if topic in st.session_state.selected_topics:
                        st.session_state.selected_topics.remove(topic)
                    else:
                        st.session_state.selected_topics.append(topic)
                    st.rerun()
                    
        st.write("")
        col_space, col_next = st.columns([2, 1])
        with col_next:
            if st.button("Fortsätt till frågor ➡️", type="primary", use_container_width=True):
                if not st.session_state.selected_topics:
                    st.error("⚠️ Du måste välja minst ett ämnesområde för att kunna fortsätta.")
                else:
                    # 1. Randomly sample exactly 5 questions per selected topic for this session run
                    sampled_questions = []
                    for topic in st.session_state.selected_topics:
                        topic_questions = questions_db.get("topics", {}).get(topic, [])
                        k = min(len(topic_questions), 5)
                        sampled = random.sample(topic_questions, k)
                        for q in sampled:
                            sampled_questions.append((topic, q))
                    
                    # 2. Save in session state so it stays stable while user fills out form
                    st.session_state.active_questions = sampled_questions
                    st.session_state.current_step = 2
                    st.rerun()

    # --- STEP 2: QUESTIONS & COMMENTS FORM ---
    elif st.session_state.current_step == 2:
        st.subheader("Besvara frågorna inom dina valda ämnesområden")
        st.write("Här visas upp till 5 slumpmässigt utvalda frågor per valt ämne. Ange dina ståndpunkter och förklara gärna med kommentarer.")
        
        # Retrieve or fall back to sample if not set
        active_questions = st.session_state.active_questions
        if not active_questions:
            sampled_questions = []
            for topic in st.session_state.selected_topics:
                topic_questions = questions_db.get("topics", {}).get(topic, [])
                k = min(len(topic_questions), 5)
                sampled = random.sample(topic_questions, k)
                for q in sampled:
                    sampled_questions.append((topic, q))
            st.session_state.active_questions = sampled_questions
            active_questions = sampled_questions
            
        if not active_questions:
            st.error("Kunde inte hitta några frågor för dina valda ämnen.")
            if st.button("⬅️ Gå tillbaka och ändra ämnen"):
                st.session_state.current_step = 1
                st.rerun()
            return
            
        # Navigation back outside form to avoid nested submit errors
        if st.button("⬅️ Gå tillbaka till ämnesval", type="secondary"):
            st.session_state.current_step = 1
            st.rerun()
            
        st.write("")
        
        # Standard form containing the question list
        with st.form("valkompass_form", clear_on_submit=False):
            for index, (topic, q) in enumerate(active_questions):
                q_id = q["id"]
                st.markdown(f"""
                    <div style="margin-top: 1.5rem; margin-bottom: 0.5rem;">
                        <span class="badge">{topic}</span>
                        <h4 style="margin-top: 5px;">{index + 1}. {q['question']}</h4>
                    </div>
                """, unsafe_allow_html=True)
                
                # Fetch previous answers if they exist
                prev_answer = st.session_state.user_answers.get(q_id, "Ganska för")
                if prev_answer not in q["options"]:
                    prev_answer = q["options"][1] # default
                    
                prev_comment = st.session_state.custom_comments.get(q_id, "")
                
                col_radio, col_comment = st.columns([2, 3])
                
                with col_radio:
                    ans = st.radio(
                        "Ditt svar:",
                        options=q["options"],
                        index=q["options"].index(prev_answer),
                        key=f"ans_{q_id}",
                        horizontal=True
                    )
                with col_comment:
                    comm = st.text_area(
                        "Fritextkommentar (valfritt):",
                        value=prev_comment,
                        key=f"comm_{q_id}",
                        height=90,
                        placeholder="Förklara dina nyanser eller undantag..."
                    )
                st.markdown("<hr style='border: 0.5px solid #E2E8F0; margin: 1.5rem 0;'>", unsafe_allow_html=True)
                
            # Submit button directly at root level of form
            submit_clicked = st.form_submit_button("Skicka svar och starta AI-matchning 🚀", use_container_width=True)
            
        if submit_clicked:
            # Capture responses from keys
            answers = {}
            comments = {}
            for topic, q in active_questions:
                q_id = q["id"]
                answers[q_id] = st.session_state[f"ans_{q_id}"]
                comments[q_id] = st.session_state[f"comm_{q_id}"]
                
            st.session_state.user_answers = answers
            st.session_state.custom_comments = comments
            st.session_state.current_step = 3
            st.rerun()

    # --- STEP 3: LOADING SCREEN & PIPELINE LAUNCH ---
    elif st.session_state.current_step == 3:
        st.markdown("<div class='card' style='text-align: center; padding: 3rem;'>", unsafe_allow_html=True)
        st.subheader("🤖 AI-Motorn analyserar dina svar...")
        st.write("Valkompass AI genomför nu en 3-stegs matchningsanalys i realtid:")
        
        status_profiler = st.empty()
        status_matching = st.empty()
        status_synthesis = st.empty()
        progress_bar = st.progress(0)
        
        status_profiler.info("⏳ Steg 1: Skapar din ideologiska profil (Llama 3.1 8B)...")
        progress_bar.progress(15)
        
        # We wrap the pipeline in a spinner to give instant visual feedback
        with st.spinner("Beräknar partimatchning..."):
            try:
                # Run the whole pipeline
                time.sleep(0.5) # small aesthetic delay
                
                # We execute the modular steps
                from ai_engine import generate_user_profile, run_parallel_matching, generate_synthesis_report
                import asyncio
                
                # Step 1: Profiler
                user_profile = generate_user_profile(
                    st.session_state.user_answers,
                    st.session_state.custom_comments,
                    questions_db
                )
                
                status_profiler.success("✅ Steg 1: Ideologisk profil skapad!")
                status_matching.info("⏳ Steg 2: Matchar mot partimanifest parallellt (Llama 3.3 70B)...")
                progress_bar.progress(50)
                time.sleep(0.5)
                
                # Step 2: Parallel Matcher
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    party_matches = loop.run_until_complete(
                        run_parallel_matching(
                            st.session_state.selected_topics,
                            user_profile,
                            manifestos_db
                        )
                    )
                finally:
                    loop.close()
                    
                status_matching.success("✅ Steg 2: Partimatchningar beräknade!")
                status_synthesis.info("⏳ Steg 3: Genererar din djupt personliga slutrapport (GPT-OSS / Llama 3.3)...")
                progress_bar.progress(80)
                time.sleep(0.5)
                
                # Step 3: Synthesis
                synthesis_report = generate_synthesis_report(
                    party_matches,
                    user_profile,
                    manifestos_db
                )
                
                status_synthesis.success("✅ Steg 3: Slutrapport genererad!")
                progress_bar.progress(100)
                time.sleep(0.5)
                
                # Save results
                st.session_state.results = {
                    "user_profile": user_profile,
                    "party_matches": party_matches,
                    "synthesis": synthesis_report
                }
                
                st.session_state.current_step = 4
                st.rerun()
                
            except Exception as e:
                st.markdown("</div>", unsafe_allow_html=True)
                st.error(f"❌ Ett oväntat fel uppstod under AI-analysen: {e}")
                if st.button("Försök igen"):
                    st.session_state.current_step = 2
                    st.rerun()
                return
        st.markdown("</div>", unsafe_allow_html=True)

    # --- STEP 4: RESULTS DASHBOARD ---
    elif st.session_state.current_step == 4:
        results = st.session_state.results
        if not results:
            st.error("Inga resultat hittades. Vänligen gör om kompassen.")
            if st.button("Börja om"):
                st.session_state.current_step = 1
                st.rerun()
            return
            
        user_profile = results["user_profile"]
        party_matches = results["party_matches"]
        synthesis = results["synthesis"]
        
        # Sort parties by match percentage in descending order
        sorted_matches = sorted(
            party_matches.items(),
            key=lambda x: x[1].get("match_percentage", 0),
            reverse=True
        )
        
        # Official Swedish political party colors for high-fidelity SVG/CSS emblems
        party_branding = {
            "S": {"bg": "#E3001B", "text": "white"},   # Socialdemokraterna - Red
            "M": {"bg": "#1B3A87", "text": "white"},   # Moderaterna - Dark Blue
            "SD": {"bg": "#00A3E0", "text": "white"},  # Sverigedemokraterna - Cyan Blue
            "V": {"bg": "#DA291C", "text": "white"},   # Vänsterpartiet - Crimson Red
            "C": {"bg": "#006F43", "text": "white"},   # Centerpartiet - Forest Green
            "KD": {"bg": "#0F3C5F", "text": "white"},  # Kristdemokraterna - Dark Navy Blue
            "L": {"bg": "#004B87", "text": "white"},   # Liberalerna - Light Blue
            "MP": {"bg": "#009640", "text": "white"}   # Miljöpartiet - Green
        }
        
        col_left, col_right = st.columns([3, 2])
        
        with col_left:
            st.subheader("📄 Din Politiska Slutrapport")
            st.markdown(synthesis)
            
            # Display overall user ideology summary card
            st.markdown("<h3>💡 Din Ideologiska Profil</h3>", unsafe_allow_html=True)
            st.markdown(f"""
                <div class="card" style="border-left: 5px solid #3B82F6;">
                    <p style="font-size: 1.1rem; line-height: 1.6; color: #334155; font-style: italic;">
                        "{user_profile.get('overall_ideology', '')}"
                    </p>
                </div>
            """, unsafe_allow_html=True)
            
        with col_right:
            st.subheader("📊 Partimatchningslista")
            st.write("Här är hur väl du överensstämmer med partiernas manifest inom dina valda ämnesområden.")
            
            for party_id, match_data in sorted_matches:
                party_info = manifestos_db.get("parties", {}).get(party_id, {})
                party_name = party_info.get("name", party_id)
                score = match_data.get("match_percentage", 50)
                justification = match_data.get("justification", "Ingen motivering tillgänglig.")
                
                # Determine colors based on matching score
                if score >= 75:
                    score_color = "#10B981" # Green
                elif score >= 50:
                    score_color = "#3B82F6" # Blue
                elif score >= 35:
                    score_color = "#F59E0B" # Orange
                else:
                    score_color = "#EF4444" # Red
                
                # Render the party results in a modern card container
                with st.container(border=True):
                    col_logo, col_desc = st.columns([1, 4])
                    
                    with col_logo:
                        # Check if a custom authentic image file exists in assets
                        logo_filename = f"{party_id.lower()}_logo.png"
                        logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "assets", logo_filename)
                        if os.path.exists(logo_path):
                            st.image(logo_path, use_container_width=True)
                        else:
                            # High-fidelity CSS fallback circle vector representing the exact official branding color!
                            brand = party_branding.get(party_id, {"bg": "#475569", "text": "white"})
                            st.markdown(f"""
                                <div style="width: 55px; height: 55px; border-radius: 50%; background: {brand['bg']}; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 1.6rem; color: {brand['text']}; box-shadow: 0 4px 10px rgba(0,0,0,0.15); border: 2px solid white; margin: 0 auto; font-family: 'Outfit', sans-serif;">
                                    {party_id}
                                </div>
                            """, unsafe_allow_html=True)
                            
                    with col_desc:
                        st.markdown(f"""
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 5px;">
                                <span style="font-weight: 700; font-size: 1.25rem;">{party_name}</span>
                                <span style="font-weight: 800; font-size: 1.25rem; color: {score_color};">{score}%</span>
                            </div>
                        """, unsafe_allow_html=True)
                        st.progress(score / 100.0)
                
                # Expander for party justification and topics
                with st.expander(f"Visa motivering och ställningstaganden för {party_name}"):
                    st.markdown(f"**AI-Analys & Matchning:**\n{justification}")
                    st.markdown("**Partiets ställningstagande i valda ämnen:**")
                    for topic in st.session_state.selected_topics:
                        topic_text = party_info.get("topics", {}).get(topic, "")
                        if topic_text:
                            st.markdown(f"**{topic}:** {topic_text}")
                            
            st.write("")
            if st.button("🔄 Börja om från början", type="primary", use_container_width=True):
                # Reset everything
                st.session_state.current_step = 1
                st.session_state.selected_topics = []
                st.session_state.user_answers = {}
                st.session_state.custom_comments = {}
                st.session_state.results = None
                st.session_state.active_questions = []
                st.rerun()

if __name__ == "__main__":
    main()
