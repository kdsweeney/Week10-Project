### Task 1A 
**Prompt:** "help me set up a streamlit app that loads a HuggingFace token from st.secrets and sends a test message to the Hugging Face Inference Router API displaying the response."
**AI Suggestion:** Created the basic app structure with st.set_page_config, secrets loading, and a POST request to the HF router endpoint with error handling for missing tokens and API failures.
**My Modifications and Reflections:** The implementation worked, i Added a check for empty string token in addition to missing key since secrets.toml might have a placeholder value.

### Task 1B
**Prompt:** "replace the hardcoded test message with st.chat_input and st.chat_message and store history in session_state, and send full history with each API request."
**AI Suggestion:** Wrapped the display loop in st.chat_message blocks and appended both user and assistant turns to a messages list in session_state.
**My Modifications and Reflections:** The full history being sent each turn lets the model remember context like the user's name across messages.

### Task 1C
**Prompt:** "help me add a sidebar with a New Chat button, a list of chats with titles and timestamps, active chat highlighting, chat switching, and a delete button "
**AI Suggestion:** Used st.sidebar with st.button for New Chat and looped over chats dict to render each entry, and used session_state to track the active chat ID.
**My Modifications and Reflections:** Had to adjust the delete button logic so deleting the active chat switches to the most recent remaining chat instead of leaving a broken state.

### Task 1D
**Prompt:** "how do i save each chat as a json file in the chats/ directory and load all chats on startup and Deleting a chat should remove the file."
**AI Suggestion:** Used json.dump on save and glob to load all JSON files in chats/ at startup, keyed by chat ID.
**My Modifications and Reflections:** Added a check so the chats/ directory is created if it does not exist, which prevents crashes on first run.

### Task 2
**Prompt:** "now we need to add streaming to the api request using stream=True and sse parsing then display chunks incrementally using st.empty and a placeholder"
**AI Suggestion:** Set stream=True on both the payload and requests.post call, iterated over response.iter_lines, parsed data, and updated a placeholder with accumulated text.
**My Modifications and Reflections:** The 1B model streams very fast so added a small time.sleep between chunk renders to make the effect visible.

### Task 3
**Prompt:** "now after each assistant response make a second api call to extract personal traits from the user message as JSON and merge into memory.json, show in sidebar expander, and inject into the system prompt"
**AI Suggestion:** Sent a focused extraction prompt asking the model to return a JSON object of traits, merged the result into the existing memory dict and prepended a summary to the system message.
**My Modifications and Reflections:** The small model sometimes returns inaccurate JSON so wrapped the parse in a try/except and only update memory when parsing succeeds.
