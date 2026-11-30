# Three-minute demonstration

The submission calls for a public or unlisted YouTube video at most three minutes long. Record only after testing the actual microphone and browser speech service in the intended browser. [Official Round 2 brief](https://hackos.scaler.com/wispr/dashboard.html)

| Time | Show and say |
|---|---|
| 0:00–0:20 | A small factory supervisor receives production and quality updates by voice, then retypes them into multiple tools. KaryaFlow turns one instruction into the corresponding business records. |
| 0:20–0:40 | Open a fresh fictional workspace, show Job 104 and the agreed ₹250 rate, select Hindi / Hinglish and enable audio replies. |
| 0:40–1:25 | Start speaking. Say “Job number 104 ke 80 pieces ready hain, usme se 5 reject hue hain. Accepted pieces dispatch ke liye ready karo aur invoice draft banao.” Show the browser's transcript and the five proposed actions. Let KaryaFlow speak the review. |
| 1:25–1:45 | Expand the quality and billing steps. Point out 75 accepted, a 75-unit reservation and the ₹18,750 draft. Explain that the order and stock are untouched before authorization. |
| 1:45–2:15 | Once listening resumes after the readback, say “Haan, confirm karo.” If the browser does not resume, select **Speak a response** first. Show the committed workflow and let the spoken completion play. |
| 2:15–2:40 | Open Inventory, Billing and Audit History. Show the reservation, download the draft, and show the committed events. |
| 2:40–3:00 | Explain the transaction, stale-plan and duplicate protections. Browser recognition depends on the browser and may require internet. Type input uses the same workflow. |

Run `docker compose up --build` and open http://localhost:3000. Allow microphone access on that origin. Pick **Fresh demo** and confirm to create a separate fictional workspace. This preserves earlier demo records. A clean workspace has zero produced units for Job 104. If recognition is unavailable, label any manual fallback honestly and record the required voice take when a supported microphone and service are available.
