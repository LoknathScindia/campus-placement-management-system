# Campus Placement Management System Interactive Wireframes

Open [index.html](index.html) in a modern browser. No server, network connection, database, or installation is required.

Use **Page** and **Frame** in the dark top bar to navigate the design, or interact with buttons within a frame. **Desktop**, **Tablet**, and **Mobile** preview the responsive frames. Page 07 opens the seven requested mobile screens directly at 390 px. Desktop frames are 1440 × 1024 px minimum, tablet 768 × 1024 px minimum, and mobile 390 × 844 px minimum; longer content scrolls.

The prototype is an editable HTML/CSS/JavaScript design artifact. Text, layout, states, and reusable controls can be edited in `index.html`, `styles.css`, and `app.js`. A separate [editable Figma design](https://www.figma.com/design/xwd96uF5N2Trl7v7AvkQ5Q) contains the desktop and mobile frames. Its native prototype links and component library remain incomplete; the clickable workflows are in the browser prototype.

## Try the workflows

1. Open **02 Login Page**. The fictional accounts `student@cpms.demo`, `officer@cpms.demo`, and `recruiter@cpms.demo` lead to their respective dashboards. Enter `wrong` as the password to show the invalid-credentials state.
2. As a student, open **Recruitment Drives → View details → Apply → Confirm Application**. The application appears in **My Applications**; return to the drive to see duplicate prevention. Screen 07 shows ineligibility.
3. In **My Profile**, save academic changes to reset verification. Use **Page 04 → Student Verification** to verify the profile again.
4. In the officer module, create and save a draft; open **Recruitment Drive Publication** and confirm publication. Create an interview schedule and view it on the student schedule screen.
5. In the recruiter module, open an assigned drive, review an applicant, mark the application under review, and submit a proposed outcome. In the officer module, publish the outcome, then view the student's published result.
6. Open reports, apply filters, and export a fictional sample CSV. Open the access-denied screen from the recruiter drive list or screen selector.

Prototype state exists only in the current browser tab and resets on refresh. No real authentication, authorization, persistence, server validation, or database action is performed. Data and outcomes are fictional, and the SDG screen makes no claim of measured impact.

## Coverage

Pages 00–09 provide overview, reusable components, public/authentication screens, student, placement officer, recruiter, system and SDG states, mobile access, user-flow diagrams, and FR-01–FR-14 traceability. The frame selector contains all 32 named desktop screens. Screen 08 opens a modal, and relevant actions use accessible text, visible focus styles, notifications, and confirmation dialogs.

