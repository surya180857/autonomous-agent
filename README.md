# Vibe-Trading $5 Agent

<div align="center">
  <h3>An Enterprise-Grade, Self-Evolving Swarm Trading Agent</h3>
  <p>
    Built with Python, React, and Pixi.js. Empowering autonomous trading with robust AI architecture.
  </p>
  
  <a href="./LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-F4D35E.svg?style=flat-square&labelColor=6E1423"></a>
  <img alt="Status: prototype" src="https://img.shields.io/badge/status-active%20development-F4F1EA.svg?style=flat-square&labelColor=6E1423">
</div>

---

## 🚀 Overview

Vibe-Trading $5 Agent is an advanced, multi-agent trading framework designed to survive and thrive on ultra-low capital. It merges the visual game-engine interface of **Munder Difflin** with the sophisticated, enterprise-grade swarm intelligence architecture of **Vibe-Trading**.

## 🧬 Architecture

- **Visual Engine**: A full React + Pixi.js 2D office floor UI that renders internal AI swarm workers as avatars in real-time.
- **Swarm Intelligence**: A multi-agent framework where the Meta-Programmer, Risk Governor, and Researcher operate concurrently to generate signals.
- **Advanced QuantLib**: Built-in mathematical finance libraries for portfolio analytics, Monte Carlo VaR, and Sharpe optimization.
- **Shadow Account**: Safe execution environment for RL policies to backtest and paper-trade without risking live capital.

## ⚙️ Quick Start

```bash
# Clone the repository
git clone https://github.com/surya180857/autonomous-agent.git
cd autonomous-agent

# Install dependencies (Python 3.10+ required)
pip install -r requirements.txt

# Configure Environment
# Copy the example env file and add your Binance API keys
cp .env.example .env

# Start the Agent Backend
python3 -m app.main
```

## 🤖 Dual-Provider LLM Setup (OmniRoute & OpenRouter)
This agent is strictly configured for a `$0` cost policy using free LLMs. You can seamlessly switch between **OmniRoute** (local AI proxy) and **OpenRouter** in your `.env` file:

```env
ACTIVE_LLM_PROVIDER=omniroute  # Or 'openrouter'
```
*When using OmniRoute, ensure the OmniRoute daemon is running on port `20128` (e.g. `omniroute serve --daemon`).*

## ⚖️ License

This project is open-source under the **MIT License**. See the `LICENSE` file for more details.
