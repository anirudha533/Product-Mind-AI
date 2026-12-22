# ProductMind AI · Demo transcript

The video uses actual browser captures, a synthetic English voice and shortened wait times. NovaTech is a fictional company. The order and ticket are local demo records. The workshop guide was indexed in an isolated copy of the knowledge base.

## 00:00　ProductMind AI

Can a support chatbot answer a follow-up, check stock, and show where it found an answer?

Let's try ProductMind AI with NovaTech, a fictional electronics company. This demo runs locally on a Mac.

## 00:13　Product search and memory

I search for the NovaBook Air. The chatbot looks it up in the company catalogue.

Now I ask, “Is it in stock?” The chatbot remembers the Air and checks inventory. Eight are available.

What about the Pro? I changed the laptop, but the chatbot kept the stock question. The Pro is sold out.

## 00:32　Support tools

The comparison tool shows both laptops together. The Pro has twice the memory and twice the storage.

When I give an order number, the tracking tool checks the demo order records. This order has shipped.

I dropped my laptop. Is that covered? The warranty tool says no and shows the policy file.

For a broken keyboard, the chatbot creates a local support ticket. The customer gets a ticket number.

## 00:59　Troubleshooting with sources

For a Wi-Fi problem, Qwen gives three steps and cites the troubleshooting guide. You can check the instructions yourself.

## 01:06　Dashboard and model comparison

Here's the dashboard. It lets the support team test questions before customers ask them.

The two models are Qwen and SmolLM2. Both have been trained on examples of NovaTech support conversations.

I select both models, leave document search on, and turn off tools. Let's ask where the recycling desk is.

Both models say Cedar Hall, Room 12. The reference above their answers confirms the location.

## 01:34　Upload and verify a guide

Now let's add a workshop guide. It says registration closes Friday and the robotics workshop is in Maple Hall.

I choose the file and click Upload and index.

The app splits the guide into two searchable sections. We can use the new information without training either model again.

With both models selected, I ask, “Where is the robotics workshop?”

Both models find Maple Hall. Look above the answers. The source names the uploaded file and its Venue section.

## 02:04　Evaluation and limitations

We tested five setups on the same 170 English questions. Looking up company documents improved both models.

With memory, tools and answer checks, both versions got 165 questions right. Qwen was faster on this Mac.

Both missed five questions. For example, a customer asked for a shipping quote and got the product price instead.

These scores describe a repeat test on accessories. Real customer questions may be different. The full report is on GitHub.

[Step 11 report](../training/evaluation/step11/README.md) · [Notebook guide](../notebooks/README.md)
