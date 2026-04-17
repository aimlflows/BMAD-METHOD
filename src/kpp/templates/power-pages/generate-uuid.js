// generate-uuid.js
// Simple UUID v4 generator using Node.js built-in crypto.
// Usage: node generate-uuid.js

const { randomUUID } = require('crypto');

console.log(randomUUID());
