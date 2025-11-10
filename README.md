# Decentralized Prediction Market

A blockchain-based prediction market platform that allows users to create, participate in, and resolve prediction events using smart contracts.

## Overview

This project implements a fully decentralized prediction market system where users can:
- Create prediction events on various topics
- Place bets using prediction tokens
- Participate in market resolution through oracle services
- Earn rewards based on correct predictions

## Architecture

### Smart Contracts
- **Factory Contract**: Manages event creation and market deployment
- **Market Contract**: Handles betting logic and token distribution
- **Oracle Contract**: Provides external data for event resolution
- **Settlement Contract**: Manages final payouts and rewards

### Backend Services
- **API Server**: RESTful API for frontend integration
- **Oracle Service**: Automated event monitoring and resolution
- **Database**: MongoDB for off-chain data storage
- **Validation Layer**: Comprehensive data validation and security

## Key Features

- **Decentralized**: No central authority controls the markets
- **Transparent**: All transactions recorded on blockchain
- **Secure**: Smart contract-based betting with automated settlement
- **Scalable**: Modular architecture supporting multiple event types
- **User-friendly**: Simple API for easy integration

## Technology Stack

- **Blockchain**: Ethereum-compatible smart contracts (Solidity)
- **Backend**: Node.js with Express.js
- **Database**: MongoDB
- **Blockchain Integration**: Web3.py for contract interaction
- **Testing**: Comprehensive test suite for contracts and APIs

## Getting Started

### Prerequisites
- Node.js
- Python
- MongoDB
- Ethereum wallet/testnet access

### Installation

1. Clone the repository
```bash
git clone git@github.com:Xunflash/COMP6452-Decentralized-Prediction-Market.git
cd COMP6452-Decentralized-Prediction-Market
```

2. Install backend dependencies
```bash
cd backend
npm install
pip install -r requirements.txt
```

3. Deploy smart contracts
```bash
cd scripts
python deploy.py
```

4. Start the backend services
```bash
cd backend
npm start
python src/service/oracle.py
```

## Project Structure

```
├── contracts/          # Smart contracts (Solidity)
├── backend/            # Backend API and services
├── scripts/            # Deployment scripts
├── tests/              # Test files
└── cli/                # Command-line interface tools
```

## Contributing

**Backend Services:** Zixin Zhao (z5452016); Yucan Xun(z5452016)
**Contract Development:** Yucan Xun(z5452016); Tong Ding (z5490086)
**Database Design:** Xianyu Cai (z5454843)
**Testing & Deployment Scripting:** Yinan Chen (z5616471)
