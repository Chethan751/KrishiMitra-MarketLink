import '@testing-library/jest-dom';

// JSDOM HTMLMediaElement mocks for video playback testing
window.HTMLMediaElement.prototype.play = () => Promise.resolve();
window.HTMLMediaElement.prototype.pause = () => {};
