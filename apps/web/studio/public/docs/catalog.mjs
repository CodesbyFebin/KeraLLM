// Curated guides for the implemented runtime, not the target architecture.
// Times are estimates for reading/setup, not model downloads or inference.
export const wiki='https://github.com/CodesbyFebin/KeraLLM/wiki';
export const repo='https://github.com/CodesbyFebin/KeraLLM';
const entry=(id,title,ml,desc,time,level,icon,steps,action)=>({id,title,ml,desc,time,level,icon,steps,action});
const step=(title,body,code)=>({title,body,code});
export const guides=[
 entry('quick-start','Quick Start — Existing Provider','തുടങ്ങാം','Run KeraLLM against an existing vLLM provider endpoint.','10 min','Beginner','globe',[
  step('Install prerequisites','Python 3.12, Node 22 or 24, pnpm 11.25.0. Clone the repository and run from its root.',"git clone https://github.com/CodesbyFebin/KeraLLM.git\ncd KeraLLM\npython -m venv .venv\nsource .venv/bin/activate\npip install -e '.[dev]'\npnpm install --frozen-lockfile\ncp .env.example .env"),
  step('Configure the private environment','Generate a random per-user token. In .env set KERALLM_USERS to a JSON user-to-token map and set VLLM_BASE_URL, VLLM_MODEL_NAME and the real VLLM_API_KEY if required. Never commit .env.',"python -c 'import secrets; print(secrets.token_urlsafe(32))'"),
  step('Start the backend','Source the private environment in the first terminal.',"set -a; source .env; set +a\nuvicorn agents.api:app --port 8080"),
  step('Build Studio and start Next.js','In a second terminal, use the same environment. Open http://localhost:3000 and enter the operator-issued token in Settings. A healthy gateway is not proof of working inference.',"set -a; source .env; set +a\npnpm --filter @kerallm/web build:studio\npnpm dev"),
  step('Verify the gateway','Expect DB liveness; configure and test the actual model separately.',"curl --fail http://127.0.0.1:8080/health")
 ],{label:'Open browser Studio',href:'../index.html#chat'}),
 entry('docker','Local Docker Deployment','ഡോക്കർ','Bring the whole stack up with Docker Compose and GPU profiles.','15 min','Intermediate','cpu',[
  step('Configure the stack','Copy .env.example to .env. Set an operator token map, strong URL-safe POSTGRES_PASSWORD, real provider endpoints and model identifiers. Choose storage and GPU capacity.',"docker compose config --quiet"),
  step('Start the core services','Start the gateway, web and configured supporting services. Check logs and status.',"docker compose up --build\n# In another terminal\ndocker compose ps"),
  step('Add GPU profiles only when ready','Profiles text, image, voice and video require compatible weights and actual GPU resources. Set VLLM_IMAGE and the appropriate model paths before enabling profiles. Do not enable all profiles by default.',"docker compose --profile text up --build"),
  step('Production readiness','Configure TLS, PostgreSQL backups, private Redis and GPU endpoints, quotas, retention and live smoke tests. See Deployment in Reference.')
 ]),
 entry('browser-studio','Browser Studio 2.0','ബ്രൗസർ സ്റ്റുഡിയോ','Run small models entirely in the browser — no inference server needed.','8 min','Beginner','globe',[
  step('Choose a runtime','Open KeraChat. Transformers.js uses ONNX CPU/WASM; WebLLM requires WebGPU; wllama runs compatible GGUF weights; Chrome Prompt API requires native support. These are upstream models, not trained KeraLLM weights.'),
  step('Install only what you need','Open Settings and approve the first model download or select a local GGUF. Allow sufficient disk and memory. Model weights are not bundled; browser storage can be evicted.'),
  step('Try a local prompt','Choose a loaded model and send a Malayalam or English prompt. Output quality depends on the model. No response is invented if a runtime cannot load.'),
  step('Try local documents','Attach a supported PDF, Markdown or text file. The multilingual embedding model requires first download; retrieval and citations operate locally.'),
  step('Offline and privacy','After the app cache is installed and model assets are available, disconnect and reload. Pages cannot use multithreaded WASM because it lacks COOP/COEP. Native prompt availability varies. Cloud requires separate consent and credentials.')
 ],{label:'Open KeraChat',href:'../index.html#chat'}),
 entry('ecosystem','Ecosystem 3.0','ആവാസവ്യവസ്ഥ','How Learn, Create, Voice, Lab, Data, Train, Bench, and Hub fit together.','10 min','Beginner','layout-grid',[
  step('Explore the modules','KeraLearn has 78 script items with audio; KeraCreate provides local text workflows; KeraVoice supports connected speech. KeraData, KeraTrain and KeraBench display stored evidence, not live fabricated metrics.'),
  step('Use KeraLab locally','Load a CSV, JSON or JSONL dataset and query it with DuckDB WASM or run Python in the isolated Pyodide notebook. Code runs in an opaque sandbox with restricted network access.'),
  step('Understand the Hub','Import actual GGUF weights through Settings, check upstream model licenses, and see unreleased checkpoint states explicitly.'),
  step('Connected features','Server workspaces, cloud media and competitions need an authenticated gateway; they are not available on the local-only Pages preview.')
 ],{label:'Explore KeraLLM',href:'../../'}),
 entry('voice-agent','Voice Agent','ശബ്ദ ഏജന്റ്','Record, transcribe, reason, and speak back in Malayalam.','12 min','Intermediate','mic',[
  step('Configure speech','The operator sets SARVAM_API_KEY on the gateway for the Sarvam voice route, or configures the gateway STT and TTS providers for the core voice route. No provider key is sent to the browser.'),
  step('Open KeraVoice','On the connected deployment, enter the workspace token and enable cloud consent in Settings. Record with mic permission or select an audio file. The displayed waveform uses actual microphone samples.'),
  step('Transcribe or speak','Choose Transcribe for speech-to-text, Speak for text-to-speech, or the voice action for a turn. Review the real transcript and use audio playback/download when returned.'),
  step('Know the limits','This uses turn-based recording and provider requests. Full-duplex Pipecat, barge-in and local native Malayalam speech checkpoint are not shipped. Pages disables cloud speech.')
 ],{label:'Open KeraVoice',href:'../index.html#voice'}),
 entry('training','Training','പരിശീലനം','From raw Malayalam corpus to an aligned, exportable checkpoint.','20 min','Advanced','cpu',[
  step('Prepare licensed data','Review training and redistribution rights, consent, sensitive data and split provenance. Install training dependencies. NFC normalization and exact deduplication alone do not ensure privacy or quality.',"pip install -e '.[train]'\npython -m training.data.pipeline --input corpus.jsonl --output data/clean.jsonl"),
  step('Train a tokenizer','Use the cleaned training split and evaluate on held-out Malayalam text.',"python -m training.models.tokenizer --input data/clean.jsonl --output checkpoints/tokenizer"),
  step('Continue pretraining and align','Supply a real compatible model directory and GPU, then separately prepare SFT messages and DPO preference pairs. These are commands, not completed training.',"bash training/scripts/train_pretrain.sh --model /path/to/model --dataset data/clean.jsonl --output checkpoints/pretrain --steps 100\nbash training/scripts/train_sft.sh --model checkpoints/pretrain --dataset sft.jsonl --output checkpoints/sft\nbash training/scripts/train_dpo.sh --model checkpoints/sft --dataset dpo.jsonl --output checkpoints/dpo"),
  step('Export and evaluate','Verify the exported weights using the scripts and held-out evaluation. No production KeraLLM chat checkpoint has been released; KeraTrain displays measured data coverage, not a training run.',"bash training/scripts/export_weights.sh checkpoints/dpo")
 ],{label:'Inspect corpus evidence',href:'../index.html#train'}),
 entry('keralab','KeraLab Workspace','ലാബ്','Authenticated notebooks, datasets, and scored challenges.','12 min','Intermediate','flask-conical',[
  step('Start with the local lab','Run actual Python or SQL against a dataset. The browser-only lab keeps notebooks and data on your device.'),
  step('Connect to the full workspace','On a configured full-stack deployment, open the server workspace and enter your token. Upload private data only when you have rights to process it; record source and license.'),
  step('Save versions','Use the authenticated notebook editor and version-aware saves. Local execution is isolated; do not paste secrets into notebook code.'),
  step('Publish challenges deliberately','Choose permitted input columns and labels. Entrants submit predictions and the server calculates exact-match scores. Published input copies require separate deletion. No GPU jobs, cash prizes or identity verification are implied.')
 ],{label:'Open local KeraLab',href:'../index.html#lab'}),
 entry('security','Security & Privacy','സുരക്ഷ','Owner-scoped data, honest cloud behaviour, and license respect.','8 min','Beginner','shield',[
  step('Control data','Local chat and notebook records stay in browser storage. Connected records require operator-issued tokens and are owner-scoped. Data sent to a configured provider is subject to its processing terms.'),
  step('Consent and credentials','Cloud requests need explicit consent and authentication; do not put provider keys or access tokens in code. Local-only engines do not silently fall back to cloud. Hybrid may use cloud only with consent.'),
  step('Manage deletion','Export or clear local data using Settings. Delete connected records through authenticated routes; separately remove published copies and generated media where applicable. Storage eviction is possible.'),
  step('Respect licensing','Verify the source and license of model weights, datasets, audio and contributions. Read the Security and Model Card references before deployment.')
 ])
];
export const tutorials=[
 entry('first-chat','First Chat in Manglish','ആദ്യ ചാറ്റ്','Try a local model and review the result.','3 min','Beginner','message-square',[step('Select and load a real model','Use the Browser Studio guide to download or import a compatible model.'),step('Try a Malayalam or Manglish prompt','If the model struggles, use the known-phrase transliteration tool; fluent answers are not guaranteed.','Ente gramathinte charithram onnu parayamo?')],{label:'Try chat',href:'../index.html#chat'}),
 entry('learn-script','Learn the Malayalam Script','മലയാളം പഠിക്കാം','Practice real script audio and quizzes.','5 min','Beginner','book-open',[step('Choose a lesson','Open the vowels, consonants, chillu or conjuncts lesson. Select a script item and play its bundled audio.'),step('Try a quiz','Answer the displayed choices and check your local progress. No account or cloud service is needed.')],{label:'Open KeraLearn',href:'../learn/index.html'}),
 entry('voice-turn','Talk to KeraVoice','ശബ്ദത്തിൽ സംസാരിക്കാം','Record a real speech turn with a connected provider.','4 min','Intermediate','mic',[step('Configure credentials and consent','Follow Voice Agent. This requires a server and configured provider.'),step('Speak or type Malayalam','Record an audio clip, transcribe it, or synthesize this phrase. Returned audio and transcription depend on the live provider.','എനിക്ക് കേരളത്തെക്കുറിച്ച് അറിയണം')],{label:'Open KeraVoice',href:'../index.html#voice'}),
 entry('create-brief','Create a Kerala Houseboat Brief','സൃഷ്ടിക്കാം','Write a real creative brief with local text inference.','4 min','Beginner','sparkles',[step('Open KeraCreate','Prepare a prompt in the creative workflow and choose a configured chat engine. No bundled image generator exists.'),step('Develop the prompt','Use the following as a brief; use a connected media provider only if configured.','A traditional Kerala houseboat on calm backwaters at sunset, palm trees, lush green')],{label:'Open KeraCreate',href:'../index.html#create'}),
 entry('first-notebook','Your First KeraLab Notebook','ആദ്യ നോട്ട്ബുക്ക്','Run actual Python and SQL on local data.','6 min','Intermediate','flask-conical',[step('Import JSON','Save the following as a UTF-8 file and upload it in the local KeraLab dataset picker.','[{"district":"കൊച്ചി","n":7},{"district":"കൊച്ചി","n":35}]'),step('Run Python','Put this into a Python cell and run. Expected total is 42.','print(sum(row["n"] for row in dataset))'),step('Query the same dataset','Switch to local SQL and run the query.','SELECT CAST(sum(n) AS INTEGER) AS total FROM dataset')],{label:'Run notebook',href:'../index.html#lab'}),
 entry('local-rag','Chat with a Local Document','രേഖകളുമായി ചാറ്റ്','Index a real text file and retrieve citations.','8 min','Intermediate','file-text',[step('Prepare a file','Save a text file containing a short passage you are allowed to process.'),step('Attach and index','In KeraChat, attach the file and approve the embedding download. Ask a question grounded in the passage and inspect the retrieved sources. Generative output is model-dependent.')],{label:'Open Document AI',href:'../index.html#document'}),
 entry('read-evidence','Read Corpus & Training Evidence','പരിശീലനം','Inspect measured corpus counts and readiness, not fake training curves.','5 min','Beginner','database',[step('Inspect KeraTrain','Read corpus token totals, target coverage and caveats. Download evidence if needed.'),step('Plan your training','Follow the Training guide with licensed data and compute. Do not infer model quality from tokenizer fertility.')],{label:'Open KeraTrain',href:'../index.html#train'}),
 entry('benchmark','Benchmark and Review Models','ബെഞ്ച്മാർക്ക്','Read recorded evidence and distinguish models from claims.','5 min','Intermediate','gauge',[step('Open KeraBench','Inspect the recorded tests and methodology. In-domain tokenizer comparisons are not held-out model quality scores.'),step('Review the Hub','Check actual selected weights, provenance and licenses; unreleased checkpoints remain unavailable. Report model version, hardware, test inputs and limitations.')],{label:'Open KeraBench',href:'../index.html#bench'})
];
// Allowlisted files are copied from the repo at build time, unchanged.
export const references=[
 ['architecture','Architecture','ആർക്കിടെക്ചർ','System design and service boundaries.','ARCHITECTURE.md'],
 ['api','API','എപിഐ','Real endpoints, authentication, payloads and scoring.','API.md'],
 ['deployment','Deployment','വിന്യാസം','Docker, PostgreSQL and production requirements.','DEPLOYMENT.md'],
 ['training-reference','Training & Evaluation','പരിശീലനം','Data, tokenizer, CPT, SFT and DPO commands.','TRAINING.md'],
 ['voice-reference','Voice','ശബ്ദം','Actual turn-based ASR, LLM and TTS pipeline.','VOICE_AGENT.md'],
 ['model-card','Model Card','മോഡൽ കാർഡ്','Model identity, intended use and limitations.','MODEL_CARD.md'],
 ['security-reference','Security & Privacy','സുരക്ഷ','Threat model and deployment safeguards.','SECURITY.md'],
 ['cowork-reference','Cowork & Sarvam','കൗവർക്ക്','Connected APIs and browser privacy.','COWORK.md'],
 ['pages-reference','GitHub Pages','ബ്രൗസർ','Preview scope and offline cache limitations.','GITHUB-PAGES.md'],
 ['spec-coverage','Specification Coverage','സവിശേഷതകൾ','Implementation and remaining gaps.','SPEC_COVERAGE.md']
].map(([id,title,ml,desc,file])=>({id,title,ml,desc,file,icon:'file-text'}));
export const collections={Guides:guides,Tutorials:tutorials,Reference:references};
