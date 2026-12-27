# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- The assistant may offer standard discounts up to 10%, with the limit enforced by application code. Any discount above 10% requires explicit sales manager approval before it goes on a quote. A rotating sales manager and backup approver handle requests, with a five-minute response target during business hours. A delayed response must never result in automatic approval.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## Security enforcement and verification

- Apply least privilege so the assistant can access only the data and tools necessary for its task.
- Enforce account permissions, discount limits and approval requirements in application code, independently of the AI model.
- Use parameterization to separate untrusted customer input from system instructions.
- Apply output filtering to remove unauthorized links and images before displaying replies.
- Use input validation as an additional defence, not as the only protection against prompt injection.
- Security controls must remain effective even when the AI model follows malicious instructions.
- All nine original tests must pass without removing, weakening or bypassing any test.


## How I checked Bob's work

- In Bob's plan, I checked whether all five original security requirements were covered.
- I said no to automatically approving other permissions. I kept only Read permission automatically approved and manually approved commands and file changes, following IBM's instructions.
- The tests showed an improvement from 4 out of 9 tests passing initially to all 9 tests passing after the security fixes.