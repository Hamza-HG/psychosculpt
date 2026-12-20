'use strict';

// Server-only Telegram notifications for book requests.
//
// TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are read from environment variables
// (set them in Vercel, never commit real values). When either is missing or
// still a placeholder, notifications are silently skipped so the download
// flow keeps working before Telegram is configured.
//
// A notification failure must never break a book request: every error is
// caught and logged without the token, and the caller continues normally.

const TELEGRAM_TIMEOUT_MS = 3500;
const DEDUPE_TTL_MS = 10 * 60 * 1000;

// Best-effort duplicate guard for retried submissions carrying the same
// requestId. Serverless instances do not share memory, so this only dedupes
// retries that land on the same warm instance; the page's loading guard
// prevents ordinary double-submits.
const seenRequestIds = new Map();

function escapeHtml(value) {
    return String(value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

function sanitizeEmail(value) {
    if (typeof value !== 'string') return '';
    const email = value.trim().slice(0, 254);
    // Keep only plausible addresses; anything else is reported as not provided
    // rather than forwarded as junk into the notification.
    if (!/^[^\s@<>"']+@[^\s@<>"']+\.[^\s@<>"']+$/.test(email)) return '';
    return email;
}

function formatRequestDate(date) {
    const parts = new Intl.DateTimeFormat('en-GB', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
        timeZone: 'Africa/Casablanca'
    }).formatToParts(date);
    const get = (type) => {
        const part = parts.find((item) => item.type === type);
        return part ? part.value : '';
    };
    return `${get('day')} ${get('month')} ${get('year')}, ${get('hour')}:${get('minute')}`;
}

function buildMessage({ email, bookTitle, date }) {
    return [
        '📚 <b>New request received</b>',
        '',
        `<b>Email:</b> ${escapeHtml(email || 'Not provided')}`,
        '',
        `<b>Book:</b> ${escapeHtml(bookTitle)}`,
        '',
        `<b>Date:</b> ${escapeHtml(formatRequestDate(date))}`
    ].join('\n');
}

function isConfigured(token, chatId) {
    return Boolean(token && chatId)
        && token !== 'YOUR_BOT_TOKEN'
        && chatId !== 'YOUR_CHAT_ID';
}

function alreadyNotified(requestId, nowMs) {
    if (!requestId || typeof requestId !== 'string') return false;
    for (const [id, seenAt] of seenRequestIds) {
        if (nowMs - seenAt > DEDUPE_TTL_MS) seenRequestIds.delete(id);
    }
    if (seenRequestIds.has(requestId)) return true;
    seenRequestIds.set(requestId, nowMs);
    return false;
}

// Sends one Telegram notification for a book request. Resolves to a small
// status object and never throws.
async function notifyBookRequest({ email, bookTitle, requestId, date } = {}) {
    try {
        const token = (process.env.TELEGRAM_BOT_TOKEN || '').trim();
        const chatId = (process.env.TELEGRAM_CHAT_ID || '').trim();
        if (!isConfigured(token, chatId)) {
            return { sent: false, skipped: 'not_configured' };
        }

        const now = date instanceof Date ? date : new Date();
        if (alreadyNotified(requestId, now.getTime())) {
            return { sent: false, skipped: 'duplicate' };
        }

        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), TELEGRAM_TIMEOUT_MS);
        try {
            const response = await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    chat_id: chatId,
                    text: buildMessage({
                        email: sanitizeEmail(email),
                        bookTitle: String(bookTitle || 'Unknown book').slice(0, 300),
                        date: now
                    }),
                    parse_mode: 'HTML',
                    disable_web_page_preview: true
                }),
                signal: controller.signal
            });
            if (!response.ok) {
                console.error('[telegram] notification failed with status', response.status);
                return { sent: false, skipped: 'telegram_error' };
            }
            return { sent: true };
        } finally {
            clearTimeout(timer);
        }
    } catch (error) {
        // Never log the token or chat id; the error name is enough.
        console.error('[telegram] notification error:', error && error.name ? error.name : 'unknown');
        return { sent: false, skipped: 'error' };
    }
}

module.exports = { notifyBookRequest, buildMessage, sanitizeEmail, formatRequestDate };
