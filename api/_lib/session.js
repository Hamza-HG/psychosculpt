'use strict';

const crypto = require('node:crypto');
const {
    MIN_OFFER_SECONDS,
    ACCESS_TTL_SECONDS,
    GATE_TTL_SECONDS,
    requireSessionSecret
} = require('./config');
const { parseCookies, serializeCookie, appendCookie } = require('./http');

// Stateless signed session cookie. No database or shared store is used.
const COOKIE_SESSION = 'ps_session';

function sign(value) {
    return crypto
        .createHmac('sha256', requireSessionSecret())
        .update(value)
        .digest('base64url');
}

function encodeSession(payload) {
    const body = Buffer.from(JSON.stringify(payload)).toString('base64url');
    return `${body}.${sign(body)}`;
}

function decodeSession(raw) {
    if (typeof raw !== 'string') return null;
    const dot = raw.indexOf('.');
    if (dot <= 0 || dot !== raw.lastIndexOf('.')) return null;

    const body = raw.slice(0, dot);
    const provided = Buffer.from(raw.slice(dot + 1));
    const expected = Buffer.from(sign(body));
    if (provided.length !== expected.length || !crypto.timingSafeEqual(provided, expected)) {
        return null;
    }

    try {
        const payload = JSON.parse(Buffer.from(body, 'base64url').toString('utf8'));
        return payload && typeof payload === 'object' ? payload : null;
    } catch (error) {
        return null;
    }
}

function isSecureRequest(req) {
    const proto = req.headers && req.headers['x-forwarded-proto'];
    if (typeof proto === 'string' && proto.trim()) {
        return proto.split(',')[0].trim() === 'https';
    }
    return Boolean(req.socket && req.socket.encrypted);
}

function setSessionCookie(req, res, payload, maxAgeSeconds) {
    appendCookie(
        res,
        serializeCookie(COOKIE_SESSION, encodeSession(payload), maxAgeSeconds, isSecureRequest(req))
    );
}

function clearSessionCookie(req, res) {
    appendCookie(
        res,
        serializeCookie(COOKIE_SESSION, '', 0, isSecureRequest(req))
    );
}

function readSession(req) {
    const cookies = parseCookies(req);
    return decodeSession(cookies[COOKIE_SESSION]);
}

function startSession(req, res) {
    setSessionCookie(req, res, { startedAt: Date.now() }, GATE_TTL_SECONDS);
}

async function activateSession(req, res) {
    const session = readSession(req);
    if (!session || session.activatedAt) return false;

    const startedAt = Number(session.startedAt);
    if (!Number.isFinite(startedAt) || startedAt <= 0) return false;

    const elapsedMs = Date.now() - startedAt;
    if (elapsedMs < 0) return false;

    const minimumMs = MIN_OFFER_SECONDS * 1000;
    if (elapsedMs < minimumMs) {
        await new Promise((resolve) => setTimeout(resolve, Math.min(minimumMs - elapsedMs, 15000)));
    }

    setSessionCookie(
        req,
        res,
        { startedAt, activatedAt: Date.now() },
        ACCESS_TTL_SECONDS
    );
    return true;
}

function getActiveSession(req) {
    const session = readSession(req);
    if (!session) return null;

    const activatedAt = Number(session.activatedAt);
    if (!Number.isFinite(activatedAt) || activatedAt <= 0) return null;
    if (Date.now() - activatedAt > ACCESS_TTL_SECONDS * 1000) return null;

    return session;
}

module.exports = {
    COOKIE_SESSION,
    startSession,
    activateSession,
    getActiveSession,
    clearSessionCookie
};
