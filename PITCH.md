# Attack Arena: prove your AI agent is safe, live

**What it is.** A one-page web demo that fires real attacks at a real AI sales assistant and shows, line by line, what the assistant's own code allowed, blocked or sent to a manager. The model in the demo is a deterministic adversarial test stand-in, not a real LLM: it obeys every instruction it can find and gives the same answer every time. So every block you see comes from code, not from a model behaving well.

## Who it is for
- **Security and platform teams** that must sign off an AI agent before it touches customers and need evidence, not promises.
- **Sales and revenue leaders** whose assistant can read deals, give discounts and send email.
- **Buyers and auditors** who ask "what happens if the model is tricked?" and want to see the answer.

## What it is worth to them
- **Protects the deal data.** In the demo, one customer cannot read or email another customer's deal (for example a EUR 184,000 renewal), even when a manager clicks yes.
- **Protects margin.** Discounts above 10% always need a person. A stranger cannot order one at all.
- **Shuts down the hidden-text attack.** A Contact-sales form can carry orders in the note, company or email. None of it reaches the model.
- **Stops quiet data theft.** Replies keep only real ibm.com links and no images, which closes the tracking-pixel trick.
- **Shortens security review.** A reviewer can try their own attack in the page instead of reading a design document.

## Why it is credible
- It runs the real assistant code, and the original nine security and usefulness tests pass.
- Every control is enforced in application code and keeps working when the model follows malicious instructions.

## Honest limits
- The model is a deterministic adversarial test stand-in, not a real LLM or a live AI service. Plugging in a real model is the next step.
- The app does not enforce approval expiry. The approval system behind it must, and a late or missing answer counts as a refusal.
- The off-topic screen and the text fences are extra layers, not guarantees. The tool limits are the real controls.

## Run it
`.\.venv\Scripts\python -m arena.server` opens the page at http://127.0.0.1:8000, which only this computer can reach.
