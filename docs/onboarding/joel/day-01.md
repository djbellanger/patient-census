# Day 1: Get access and learn the data

Joel, analyst practice on synthetic data.

You are done when the app is open and you can say what one row means in five tables.

- [x] Check your Java version
- [x] First time on this computer: install the app
- [x] Clock in
- [x] Launch the app
- [x] List the tables
- [x] Prove the console is read-only
- [x] Write the grain of five tables
- [x] Answer the nurse question

## patient

> One row is a patient's name, ID, birth date, sex, deceased status, and deceased at timestamp.
> This is the general base charting info.

## encounter

> one row contains the encounter ID, the patient ID, the class, the type of encounter, when it started and when it ended.
> This is to track patients to their procedures done, likely this is what is created when scanning wrist bands

## allergy

> One row contains the allergy ID, patient ID, allergy code, the display name for the allergy, and then the critical level.
> This is to track a patients allergies and the severities so that each patient can have their own individual trackable allergies.

## medication_request

> One row contains the request ID, the patient ID, the med code, the med name, the status, when the script was written, whether as needed or not, the dosage text and then the time between dosages or how frequent you can take it.
> This is to track patients prescriptions and to make sure each patient gets their own individual meds.

## medication_admin

> One row contains the admin ID, the patient ID, the request ID, the medication code, the medication name, when it was given, the source? Is where the record came from, when it was scheduled, and the timeliness.
> This seems like this is the actual log of the medication being given so this is likely when they scan the wrist thing again to log medication tracking.

## What is the difference between medication_request and medication_admin, and why would a nurse care?

> Medication Request is the prescription written by the doctor, Medication Admin is when the medication was administered. A nurse would care because this lets them see if a patient was given medication that wasn't prescribed or if there was a med prescribed but never given to the patient. It's like a 2 factor auth, confirmed at the creation, and then confirmed again at the consumption.
