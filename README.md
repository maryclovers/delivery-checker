# Delivery checker for a medicines store

A van pulls up at the back of a pharmacy store with six boxes and a piece of paper. Somebody has to check that paper against the order before anything goes on a shelf. Is it the right strength, is it the right batch, does it run out next month? I spent part of my internship year at the Central Medical Stores in Abuja, so this is the job I had in mind. It really matters, because a box of Warfarin 5mg looks an awful lot like a box of Warfarin 1mg.

So I built something that reads a photo of the paper, compares it with the order and asks a person about anything that does not match. Nothing goes into stock until somebody says yes.

[Try it on your phone](https://delivery-checker-one.vercel.app). There are three photos to pick from. The orders and suppliers are made up.

## Does it work?

I drew 50 delivery notes that look like photos, with shadows and blur and three different layouts, and hid 41 mistakes in them. It stopped all 41.

That was the second go though. In the first 50 it named 47 of 53. I looked at the ones it missed and none of those notes had gone through quietly, every one got stopped for some other reason, but it had still missed things. It was reading "5mg" as "Smg" and "02/2028" as "62/2028". There is no month 62, so that can only be a 2 with a smudge on it, and I taught it that. Then I made 50 new notes, because testing it again on the ones I had just fixed would have been cheating.

The price is the wasted questions. Over those 50 notes it asked about 44 things that were fine, nearly all of them a batch number with one letter it could not make out, and only half of the perfect notes went straight through. I could make it quieter by letting it guess. I do not want it to guess a batch number. If there is a recall, the batch number is how you find the patients.

## What it will and will not fix by itself

If a letter O sits where the supplier's own list has a number, it is a 0, and it fixes that without asking. A 3 and an 8 could be a real difference, so it asks. "Warfarin 10mg" never matches "Warfarin 1mg", however similar the words are. That one has its own test.

## Putting it online

I wanted a recruiter to be able to click a link, and I did not want to wake up to a bill.

The photo is read on your own phone, so it never gets sent anywhere, and that is also the expensive part done for free. Only the order number and the rows come to my server, which is a small FastAPI service. A request can only be so long, one visitor can only ask 30 times a minute, and nothing in it calls anything that costs money. When something breaks it writes down what broke and never what was on the note.

The tests run by themselves on GitHub every time the code changes, and they build it in Docker as well and check that it answers.

If it stopped working, the first thing I would open is `/api/health`. If that answers then the server is fine and the problem is in the reading.

## Would I let a real pharmacy use it?

Not yet, and [the privacy check](privacy/dpia.pdf) says why. I filled in the Information Commissioner's Office template for it, and it caught me out. I had written on the page that the photo never leaves your phone. True, and every word on it did, including the driver's name. The server was also holding on to visitors' addresses for much longer than the minute it needs them. Both are fixed now, with a test each, and I ran the 50 notes again to make sure it still stops all 41. There is a short [privacy notice](privacy/privacy_notice.md) too.

What I cannot fix from here is the photo sitting in somebody's camera roll. That one is for the pharmacy.

## What I would not claim

I drew these notes on a computer. Real ones have coffee on them, handwriting, stamps and a supplier who changes the layout without telling anybody. The reading is done by Tesseract, which is good at print and bad at handwriting. The 30 a minute limit is per server, so if a lot of people came at once it would be looser than it sounds. And I have not timed anybody using it, so I cannot tell you how much time it saves.

## Run it

```bash
pip install -r requirements-dev.txt        # and install tesseract
uvicorn checker.web:app                    # the page, on localhost:8000
python make_notes.py second && python evaluate.py second
python -m pytest
```

`evaluate.py final` runs the first 50 again. It scores better now than it did that day, because the fixes came from it, which is exactly why I do not count it.

Built by Clovers Akitoye. The reading uses [Tesseract](https://github.com/tesseract-ocr/tesseract) and [tesseract.js](https://github.com/naptha/tesseract.js).
