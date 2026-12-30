---
title: Data protection impact assessment
subtitle: Delivery checker for a medicines store
---

**Who this is about.** A made-up pharmacy group, Marlow Road Pharmacies, that wants to use the delivery checker in its 6 shops. The app is real and it is mine. The pharmacies are not. I filled this in the way I would if they had asked me to.

**Filled in by** Clovers Akitoye, 30 December 2026. **Data protection officer** to be named by the pharmacy.

It follows the seven steps in the Information Commissioner's Office sample template.

# Step 1. Do we need one?

The app reads a photo of a delivery note, compares it with the order and asks a person about anything that does not match.

It is mostly about boxes of medicine, and a box is not a person. But a delivery note often has a driver's name on it, a signature and a phone number, and somebody could photograph the wrong piece of paper. In a pharmacy the wrong piece of paper might be a prescription.

The law asks for an assessment when something is likely to be a high risk to people. I do not think this one is. I did it anyway, because it is new technology, it is in a pharmacy, and the guidance says that if you are not sure you should do it.

# Step 2. What happens to the information?

| Where | What is there | Who can see it | How long |
|---|---|---|---|
| The phone | The photo and all the words on it | The person holding it | Until the page is closed. If they took it with the camera, the phone keeps its own copy |
| On its way | The order number and the rows of medicines, encrypted | Nobody | Seconds |
| My server (Vercel, in the United States) | The same words, in memory | Nobody. They are not written down | Until the answer is sent |
| My server | The visitor's internet address, to count how many notes they send | Nobody | About a minute, until the next visitor |
| The log | That a note was checked, how many lines, how long it took | Me | An hour on the free plan |
| jsDelivr | The visitor's internet address, when the phone fetches the reading tool | jsDelivr | Their own rules |

**Whose information.** Delivery drivers and pharmacy staff, by accident. Patients, only if somebody photographs the wrong thing.

**How much.** For 6 shops, something like 60 notes a day.

**What people would expect.** A driver knows their name is on the note and that the pharmacy keeps it. They would not expect it to go to a server in another country.

**What it is for.** To stop the wrong medicine, the wrong batch or a short expiry date from going on the shelf.

# Step 3. Who did I ask?

Nobody yet, because the pharmacy is made up. For a real one, before it starts, I would ask

- two people who take in deliveries, what they do when the note is wet or torn
- one driver, if they mind their name being in a photo
- the pharmacist in charge, what else is lying on that counter
- whoever looks after the pharmacy's computers, about personal phones

# Step 4. Is it needed, and is it fair?

**Reason in law.** Legitimate interests. The pharmacy has a good reason to check its medicines, it cannot be done without reading the note, and very little about anybody is used. If a patient's details came in by mistake that would be health information, which needs a stronger reason, and there is not one. So the answer there is to stop it coming in at all.

**Could it be done with less?** Yes, and I found that out by doing this. See step 6.

**Will it be used for something else?** It must not be used to measure how fast staff work. The app has no names in it, so it could not do that today, and the pharmacy should agree in writing that nobody adds it.

**Telling people.** There is a [privacy notice](privacy_notice.md) with a link on the page, and one line for the driver's side of the counter.

**Sending it abroad.** The server is in the United States. Before real use, move it to London, or have the right agreement in place for the transfer.

# Step 5. What could go wrong?

| | Risk to a person | How likely | How bad | Overall |
|---|---|---|---|---|
| 1 | A driver's name, signature or number goes to a server for no reason | Probable | Minimal | Medium |
| 2 | Somebody photographs a prescription, and a patient's details are sent | Possible | Severe | High |
| 3 | The photo stays in the camera roll of somebody's own phone | Probable | Significant | High |
| 4 | Visitors' internet addresses pile up on the server | Probable | Minimal | Medium |
| 5 | The reading tool comes from another company, and somebody changes it so that it copies the photo | Remote | Severe | Medium |
| 6 | The app says yes to a wrong box and a patient is hurt | Possible | Severe | High |

# Step 6. What did I do about it?

| | What changed | Where it is now |
|---|---|---|
| 1 | **Fixed.** I had written that the photo never leaves the phone. That is true, and every word on it did. Now the page takes off any line with a driver, a signature, a phone number or an email before it sends anything, and there is a test for it | Low |
| 2 | **Partly.** The same filter takes off lines with no number in them, which is most of a prescription, and nothing is kept. It would still send a line like "Mrs Shah 28 tablets". The order number has to match a real order, so the answer comes back as unknown, but by then it has been sent | Medium |
| 3 | **Not fixed.** The app cannot reach into a phone and delete a photo. The pharmacy has to use a shop phone that does not back up, and clear it every week | Medium, and it depends on the pharmacy |
| 4 | **Fixed.** The old code only cleared them after 5,000 visitors, so an address could sit there for days. Now anybody who has been quiet for a minute is forgotten, and there is a test for that too | Low |
| 5 | **Partly.** The page now refuses the main tool if a single letter of it has changed. The smaller pieces it fetches afterwards are not covered. Before real use, keep a copy of all of it on our own server | Low |
| 6 | **Already there.** Nothing goes into stock until a person says yes, and it asks when it is not sure. On 50 test notes it stopped all 41 mistakes. Those notes were made up, so watch the first month with somebody checking behind it | Medium |

After the filter went in I ran the 50 notes again, and it stopped the same 41.

# Step 7. Should it go ahead?

**As a demo with made-up orders,** yes.

**In a real pharmacy,** not yet. Four things first.

1. Shop phones only, that do not back up photos. Pharmacy manager.
2. The server in the UK, and a signed agreement with whoever runs it. Me.
3. Our own copy of the reading tool. Me.
4. Talk to the people in step 3 and change this if they say something I did not think of. Me.

Nothing here is still a high risk after those four, so the pharmacy would not have to ask the ICO first. If it goes ahead without number 1, then risk 3 stays high and it would.

**Signed off by** nobody. That is for the pharmacy and its data protection officer. I am not a lawyer.

**Look at it again** after the first month, or the day anybody wants to add something to it.

*The ICO's guidance was under review when I wrote this, because of the Data (Use and Access) Act 2025, so check it has not changed. [How do we do a DPIA?](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/data-protection-impact-assessments-dpias/how-do-we-do-a-dpia/)*
