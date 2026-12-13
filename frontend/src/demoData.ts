// Static synthetic demo fixtures; not live customer records.
export const customers = [
  {
    "id": "a4ab87",
    "name": "Alice Kingsley",
    "email": "alice.kingsley@wonderland.com",
    "is_blocked": true,
    "status": "active",
    "tier": "basic",
    "quota": 6
  },
  {
    "id": "f556c0",
    "name": "Bob Stone",
    "email": "bob.stone@granite.com",
    "is_blocked": false,
    "status": "cancelled",
    "tier": "premium",
    "quota": 4
  },
  {
    "id": "88382b",
    "name": "Cathy Bloom",
    "email": "cathy.bloom@florals.org",
    "is_blocked": false,
    "status": "cancelled",
    "tier": "premium",
    "quota": 5
  },
  {
    "id": "888fb2",
    "name": "David Noir",
    "email": "david.noir@shadowmail.com",
    "is_blocked": true,
    "status": "cancelled",
    "tier": "basic",
    "quota": 7
  },
  {
    "id": "f1f10d",
    "name": "Eva Green",
    "email": "eva.green@ecosoul.net",
    "is_blocked": false,
    "status": "active",
    "tier": "basic",
    "quota": 9
  },
  {
    "id": "e6376d",
    "name": "Frank Ocean",
    "email": "frank.ocean@seawaves.io",
    "is_blocked": false,
    "status": "active",
    "tier": "premium",
    "quota": 9
  }
]

export const articles = [
  {
    "title": "How to Reserve a Spot for an Event",
    "content": "If a user asks how to reserve an event:\n\n- Guide them to the CultPass app\n- Instruct them to browse the experience catalog and tap 'Reserve'\n- If it's a premium or limited event, check if reservation confirmation is required via email\n- Remind them to arrive at least 15 minutes early with their QR code visible\n\n**Suggested phrasing:**\n\"You can reserve an experience by opening the CultPass app, selecting your desired event, and tapping 'Reserve'. Be sure to arrive 15 minutes early with your QR code ready.\"",
    "tags": "reservation, events, booking, attendance"
  },
  {
    "title": "What's Included in a CultPass Subscription",
    "content": "Each user is entitled to 4 cultural experiences per month, which may include:\n- Art exhibitions\n- Museum entries\n- Music concerts\n- Film screenings and more\n\nSome premium experiences may require an additional fee (visible in the app).\n\n**Suggested phrasing:**\n\"Your CultPass subscription includes 4 curated experiences each month. You can choose from museums, concerts, film events and more. Premium events may have an extra cost, which is shown during reservation.\"",
    "tags": "subscription, benefits, pricing, access"
  },
  {
    "title": "How to Cancel or Pause a Subscription",
    "content": "Users can manage their subscription via the app > 'My Account' > 'Manage Plan'.\n\n- Cancel: Effective at the end of the billing cycle\n- Pause: Preserves user data, resumes automatically when reactivated\n- Do NOT offer refunds unless approved by support lead\n\n**Suggested phrasing:**\n\"You can cancel or pause your subscription at any time via the 'My Account' section in the CultPass app. Cancelation takes effect at the end of your billing cycle.\"",
    "tags": "cancelation, pause, subscription, billing"
  },
  {
    "title": "How to Handle Login Issues?",
    "content": "Most login issues are resolved with password reset:\n\n- Ask the user to tap 'Forgot Password' on the login screen\n- Ensure they are using the correct registered email\n- If they did not receive the reset email, check spam folder or retry after 10 minutes\n- For persistent login issues, escalate to human support\n\n**Suggested phrasing:**\n\"Try tapping 'Forgot Password' on the login screen. Make sure you're using the email associated with your account. If the email doesn't arrive, check spam or try again in a few minutes.\"",
    "tags": "login, password, access, escalation"
  },
  {
    "title": "How to Update Account Information",
    "content": "Users can update their personal information through the My Account section of the CultPass app. For changes that cannot be completed through the app, contact human support.",
    "tags": "account, profile, email, personal information"
  },
  {
    "title": "How to Handle Duplicate Charges",
    "content": "If a customer reports a duplicate charge, request the transaction dates and amounts. Escalate the issue to billing support for investigation. Do not promise a refund.",
    "tags": "billing, payment, duplicate charge, refund"
  },
  {
    "title": "How to Resolve App Crashes",
    "content": "Restart the CultPass app, check for available updates, and restart the device. If the app continues crashing, contact technical support with the device model and operating system.",
    "tags": "technical, app, crash, troubleshooting"
  },
  {
    "title": "How to Check Subscription Status",
    "content": "Users can view their subscription status, membership tier, and monthly experience quota through My Account. Support can also retrieve this information using the registered email address.",
    "tags": "subscription, status, membership, quota"
  },
  {
    "title": "How to Cancel an Event Reservation",
    "content": "Open the CultPass app and locate the reservation under My Reservations. Follow the available cancellation instructions. If cancellation is unavailable, contact support.",
    "tags": "reservation, cancellation, booking, events"
  },
  {
    "title": "What to Do When a QR Code Does Not Work",
    "content": "Ensure the correct reservation is selected and increase screen brightness. Restart the app if necessary. If the QR code still fails, ask event staff or contact CultPass support.",
    "tags": "qr code, technical, ticket, attendance"
  },
  {
    "title": "How to Handle Blocked Accounts",
    "content": "Support can check whether a customer account is blocked using the registered email address. Blocked accounts must be reviewed by human support before access can be restored.",
    "tags": "account, blocked, access, escalation"
  },
  {
    "title": "What Happens When an Event Is Fully Booked",
    "content": "If an experience has no available reservation slots, users should browse alternative experiences or check the catalog later for availability. Support cannot guarantee additional spots.",
    "tags": "events, availability, fully booked, reservation"
  },
  {
    "title": "How to Handle Failed Payments",
    "content": "Verify that the payment details are correct and that the payment method has sufficient funds. Retry the payment. If the issue persists, contact billing support.",
    "tags": "billing, payment, failed, transaction"
  },
  {
    "title": "How to Request a Refund",
    "content": "Customers requesting refunds should provide the reason for the request and relevant transaction information. Refund requests must be escalated to human support for approval. Do not guarantee refunds.",
    "tags": "refund, billing, payment, escalation"
  }
]
