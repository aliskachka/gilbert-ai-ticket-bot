Introducing...          

                        Gilbert — AI IT Operations Assistant

What we’re building 
An AI IT assistant, aka Gilbert or Gil
Input: your rough notes (what you did, what happened, errors, next steps)
Output: a clean, professional update in a consistent format.



STEP 1: Setting Up 
The first thing we did was create our main project folder for Gilbertand add all the necessary files to keep everything organized. Before building anything complex, we kept it simple and tested a basic input and output to make sure everything was running correctly. This helped us confirm our setup worked and that our environment was configured properly. Once we knew the foundation was solid, we were ready to move on to more structured and advanced features.


STEP 2: Keeping My API Key Safe
To keep my API key private, I saved it in a local .env file instead of putting it directly in my code. I created a .gitignore file in the main project folder and added .env to it so Git will never upload my secret key to GitHub. I also made a .env.example file as a safe template to show what variable is needed without sharing the real key. Along the way, I fixed my Git setup so only the ticket-bot folder is tracked. I confirmed everything worked by checking that .env is being ignored, which means my API key stays hidden.


STEP 3: Advancing Gilbert
Now we want Gilbert to feel like an actual AI assisnant.In this step, I transformed Gilbert from a simple script into a structured AI assistant that can intelligently understand what a user is asking and respond in different modes. Instead of just sending text to a model and printing a reply, I built a routing system that classifies the user’s request into one of three categories: SOP documentation, troubleshooting, or technical research. The router prompt analyzes the input and returns structured JSON indicating which mode to use, along with a confidence score and reasoning. This makes Gilbert behave more like a decision-making agent rather than a single-response chatbot.

Once the mode is determined, Gilbert sends the input to a specialized system prompt designed specifically for that task. Each mode has strict JSON schemas (SOP format, troubleshooting plan format, or error analysis format), which forces the model to return structured, predictable output instead of messy text. I also implemented a safe JSON parsing function that retries once if the model returns invalid JSON, making the system more reliable and production-minded.

Finally, the structured JSON response is formatted into clean, readable output for the user. The program reads multi-line input from the terminal, routes it intelligently, generates the correct structured response, and prints it in a professional format. At this point, Gilbert isn’t just “calling OpenAI” — it’s acting like a lightweight AI agent with routing logic, task specialization, output validation, and structured reasoning.