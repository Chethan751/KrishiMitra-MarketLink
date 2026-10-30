import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import App from './App';

describe('KrishiMitra MarketLink Frontend Landing Page Exact Match', () => {
  it('renders branding and top navigation links', () => {
    render(<App />);

    // Check branding
    expect(screen.getAllByText(/KrishiMitra/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/MarketLink/i).length).toBeGreaterThan(0);

    // Check top navigation links matching reference
    expect(screen.getAllByText('Home').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Market Prices').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Nearby Markets').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Smart Sell').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Knowledge Hub').length).toBeGreaterThan(0);
    expect(screen.getAllByText('About').length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Login/i).length).toBeGreaterThan(0);
  });

  it('renders hero section with Kannada headline and CTA buttons', () => {
    render(<App />);

    // Kannada headline
    expect(screen.getByText(/ನಮ್ಮ ರೈತರು/i)).toBeInTheDocument();
    expect(screen.getByText(/ನಮ್ಮ ಹೆಮ್ಮೆ/i)).toBeInTheDocument();

    // Supporting slogan
    expect(screen.getByText(/Better Markets/i)).toBeInTheDocument();
    expect(screen.getByText(/Higher Income/i)).toBeInTheDocument();
    expect(screen.getByText(/Stronger Farmers/i)).toBeInTheDocument();

    // CTAs
    expect(screen.getByText(/Explore Market Prices/i)).toBeInTheDocument();
    expect(screen.getByText(/Find Nearby Markets/i)).toBeInTheDocument();
  });

  it('renders four feature cards and trust section', () => {
    render(<App />);

    // Feature cards
    expect(screen.getAllByText('Market Prices').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Nearby Markets').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Smart Sell').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Offline Access').length).toBeGreaterThan(0);

    // Trust section metrics
    expect(screen.getByText('150+')).toBeInTheDocument();
    expect(screen.getByText('50+')).toBeInTheDocument();
    expect(screen.getByText('10K+')).toBeInTheDocument();
    expect(screen.getByText('Reliable Data')).toBeInTheDocument();
    expect(screen.getByText('Markets in Karnataka')).toBeInTheDocument();
    expect(screen.getByText('Crops Covered')).toBeInTheDocument();
    expect(screen.getByText('Farmers Using')).toBeInTheDocument();
    expect(screen.getByText('From official sources')).toBeInTheDocument();
    expect(screen.getByText(/ರೈತ ಸಮೃದ್ಧಿ, ಕರ್ನಾಟಕದ ಪ್ರಗತಿ/i)).toBeInTheDocument();
  });

  it('renders continuous living hero background video without floating control overlay', () => {
    render(<App />);

    // Continuous video element verification
    const video = document.querySelector('video') as HTMLVideoElement;
    expect(video).toBeInTheDocument();
    expect(video).toHaveAttribute('autoplay');
    expect(video).toHaveAttribute('loop');
    expect(video.muted).toBe(true);
    expect(video).toHaveAttribute('playsinline');
    expect(video).not.toHaveAttribute('controls');

    // Confirm floating overlay controls are removed
    expect(screen.queryByText(/Explore the farm/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Rotate View/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Sowing Active/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Reset View/i)).not.toBeInTheDocument();
  });
});
