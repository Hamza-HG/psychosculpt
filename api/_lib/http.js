'use strict';

class HttpError extends Error {
    constructor(status, code, message) {
        super(message);
        this.name = 'HttpError';
        this.status = status;
        this.code = code;
        this.publicMessage = message;
    }
}

function setNoStoreHeaders(res) {
    res.setHeader('Cache-Control', 'no-store, no-cache, must-revalidate, private');
    res.setHeader('Pragma', 'no-cache');
    res.setHeader('X-Content-Type-Options', 'nosniff');
    res.setHeader('X-Robots-Tag', 'noindex, nofollow, noarchive');
    res.setHeader('Referrer-Policy', 'no-referrer');
}

function sendJson(res, status, payload, headers) {
    if (res.writableEnded) return;
    setNoStoreHeaders(res);
    res.statusCode = status;
    res.setHeader('Content-Type', 'application/json; charset=utf-8');
    if (headers) {
        for (const [name, value] of Object.entries(headers)) {
            res.setHeader(name, value);
        }
    }
    res.end(JSON.stringify(payload));
}

function redirect(res, location, status = 302) {
    if (res.writableEnded) return;
    res.statusCode = status;
    res.setHeader('Location', location);
    res.setHeader('Cache-Control', 'no-store');
    res.end();
}

function sendMethodNotAllowed(res, allowed) {
    sendJson(res, 405, {
        error: 'method_not_allowed',
        message: 'Method not allowed.'
    }, { Allow: allowed });
}

function parseCookies(req) {
    const header = req.headers && req.headers.cookie;
    const cookies = {};
    if (!header) return cookies;

    for (const part of String(header).split(';')) {
        const index = part.indexOf('=');
        if (index < 0) continue;
        const name = part.slice(0, index).trim();
        if (!name || Object.prototype.hasOwnProperty.call(cookies, name)) continue;
        let value = part.slice(index + 1).trim();
        try {
            value = decodeURIComponent(value);
        } catch (error) {
            // Keep the raw value if it is not valid URI encoding.
        }
        cookies[name] = value;
    }

    return cookies;
}

function serializeCookie(name, value, maxAgeSeconds, secure) {
    const parts = [
        `${name}=${encodeURIComponent(value)}`,
        'Path=/',
        'HttpOnly',
        'SameSite=Lax',
        `Max-Age=${maxAgeSeconds}`
    ];
    if (maxAgeSeconds <= 0) {
        parts.push('Expires=Thu, 01 Jan 1970 00:00:00 GMT');
    }
    if (secure) parts.push('Secure');
    return parts.join('; ');
}

function appendCookie(res, cookie) {
    const existing = res.getHeader('Set-Cookie');
    if (!existing) {
        res.setHeader('Set-Cookie', [cookie]);
    } else if (Array.isArray(existing)) {
        res.setHeader('Set-Cookie', existing.concat(cookie));
    } else {
        res.setHeader('Set-Cookie', [String(existing), cookie]);
    }
}

function readJsonBody(req, maxBytes = 4096) {
    return new Promise((resolve, reject) => {
        let done = false;
        let size = 0;
        const chunks = [];

        const fail = (error) => {
            if (done) return;
            done = true;
            reject(error);
        };

        req.on('data', (chunk) => {
            if (done) return;
            size += chunk.length;
            if (size > maxBytes) {
                fail(new HttpError(413, 'payload_too_large', 'Request body is too large.'));
                req.destroy();
                return;
            }
            chunks.push(chunk);
        });

        req.on('end', () => {
            if (done) return;
            done = true;
            if (chunks.length === 0) {
                resolve({});
                return;
            }
            try {
                const parsed = JSON.parse(Buffer.concat(chunks).toString('utf8'));
                if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
                    reject(new HttpError(400, 'invalid_body', 'Invalid request body.'));
                    return;
                }
                resolve(parsed);
            } catch (error) {
                reject(new HttpError(400, 'invalid_body', 'Invalid request body.'));
            }
        });

        req.on('error', (error) => {
            fail(error);
        });
    });
}

function handleError(res, error) {
    if (res.writableEnded) return;

    if (error instanceof HttpError || (error && Number.isInteger(error.status) && error.publicMessage)) {
        if (!res.headersSent) {
            sendJson(res, error.status, {
                error: error.code || 'request_failed',
                message: error.publicMessage || 'Request failed.'
            });
        } else {
            res.end();
        }
        return;
    }

    if (error && error.code === 'CONFIG_ERROR') {
        console.error('[api] configuration error:', error.message);
        if (!res.headersSent) {
            sendJson(res, 500, {
                error: 'server_not_configured',
                message: 'The server is not fully configured yet.'
            });
        } else {
            res.end();
        }
        return;
    }

    console.error('[api] unexpected error:', error && error.message ? error.message : 'unknown error');
    if (!res.headersSent) {
        sendJson(res, 500, {
            error: 'server_error',
            message: 'Something went wrong. Please try again.'
        });
    } else if (!res.writableEnded) {
        res.end();
    }
}

module.exports = {
    HttpError,
    setNoStoreHeaders,
    sendJson,
    redirect,
    sendMethodNotAllowed,
    parseCookies,
    serializeCookie,
    appendCookie,
    readJsonBody,
    handleError
};
