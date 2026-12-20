'use strict';

// Fixed, storage-free session timings.
const MIN_OFFER_SECONDS = 6;
const ACCESS_TTL_SECONDS = 600;
const GATE_TTL_SECONDS = 900;

function requireSessionSecret() {
    const secret = process.env.SESSION_SECRET || '';
    if (secret.length < 32) {
        const error = new Error('SESSION_SECRET must be set to at least 32 characters');
        error.code = 'CONFIG_ERROR';
        throw error;
    }
    return secret;
}

module.exports = {
    MIN_OFFER_SECONDS,
    ACCESS_TTL_SECONDS,
    GATE_TTL_SECONDS,
    requireSessionSecret
};
