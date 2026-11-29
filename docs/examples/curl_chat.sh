#!/bin/bash
# Natural language through the local API with curl only (no python, no jq). Studio must be running (double click the launcher first).
B=http://127.0.0.1:8765

echo "1. Ready?";  curl -s $B/api/ready; echo

echo "2. Send a prompt (add ?wait=1 to hold the connection until the email is done; takes about 20 to 60 seconds)"
curl -s "$B/api/chat?wait=1" -d '{"prompt":"Write an email for Ledgerline, accounts payable software, inviting finance directors to our webinar on February 11, 2027. Calm and practical, teal #0F766E accents. Button: Save my seat, https://example.com/webinar. Footer: Ledgerline, 410 King Street West, Toronto, ON M5V 1K4. Unsubscribe: https://example.com/unsub."}' > chat.json
ID=$(grep -o 'chat-[0-9]\{8\}-[0-9]\{6\}-[0-9a-f]\{4\}' chat.json | head -1)
echo "conversation: $ID"
echo "state / passed every check:"; grep -o '"state": "[a-z]*"' chat.json | head -1; grep -o '"valid": [a-z]*' chat.json | head -1

echo "3. Ask for a change in plain language (a new version is added; the first one is kept)"
curl -s "$B/api/chat/$ID/message?wait=1" -d '{"message":"Change the button to say Reserve my seat and leave everything else alone."}' > chat2.json
grep -o '"scope": "[a-z]*"' chat2.json | head -1

echo "4. Read it back later, any time"
curl -s "$B/api/chat/$ID" > chat_now.json; grep -o '"label": "[^"]*"' chat_now.json

echo "5. Download a version as a zip you can send (index.html plus images as files)"
curl -s -o email_v1.zip "$B/api/chat/$ID/package?version=1"; curl -s -o email_v2.zip "$B/api/chat/$ID/package?version=2"; ls -l email_v1.zip email_v2.zip

echo "6. What an error looks like (plain English, with an HTTP status)"
curl -s -w '  HTTP %{http_code}\n' $B/api/chat -d '{"prompt":""}'
