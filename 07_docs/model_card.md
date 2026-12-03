# Model card: board-aware error explainer (MAIN)

- Model: Qwen2.5-Coder 3B instruct through Ollama (CHECK: tag and digest in config.yaml). Licence: qwen-research (VERIFY terms for publishing outputs).
- Use: explain the first compile error of a beginner's Arduino sketch in a supervised lab. Not for grading. Not for unsupervised use.
- Input: sketch, first diagnostic, board block (FQBN, core version, installed libraries, pin sheet). Output: JSON with cause, explanation, hint, fix line.
- Decoding: temperature 0, token cap in config.yaml, three prompt variants frozen on the development split.
- Evaluation: offline ladder (Table 2) and a counterbalanced trial (Table 3). Known failure: weak on board-dependent errors at 3B scale (to be measured).
- Data: no participant data is used to tune the model or the prompts. No participant data leaves the station.
