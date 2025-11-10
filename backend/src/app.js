require('dotenv').config();
const express = require('express');
const cors = require('cors');
const { connectDB, getConnectionInfo } = require('./database');

const app = express();

// Initialize database connection
connectDB().catch(err => {
  console.error('Failed to connect to database:', err.message);
  process.exit(1);
});

// Basic middleware
app.use(cors());
app.use(express.json());

// Health check
app.get('/health', (req, res) => {
  res.json({ status: 'OK', message: 'Server is running' });
});

// Root route - Welcome page
app.get('/', (req, res) => {
  const dbInfo = getConnectionInfo();
  res.json({
    message: 'Welcome to Decentralized Prediction Market',
    status: 'running',
    database: {
      status: dbInfo.state,
      host: dbInfo.host,
      name: dbInfo.name
    },
    endpoints: {
      health: '/health',
      api: '/api',
      events: '/api/events',
      markets: '/api/markets',
      results: '/api/results',
      users: '/api/users'
    },
    documentation: {
      events: 'GET /api/events - List all events, POST /api/events - Create event',
      markets: 'GET /api/markets - List all markets, POST /api/markets - Create market',
      results: 'GET /api/results - List oracle results, POST /api/results - Create result',
      users: 'GET /api/users - List users, POST /api/users - Register user'
    }
  });
});

// Routes
app.get('/api', (req, res) => {
  res.json({ 
    message: 'Decentralized Prediction Market API',
    status: 'running',
    endpoints: {
      events: '/api/events',
      markets: '/api/markets',
      results: '/api/results',
      users: '/api/users'
    }
  });
});

// API Routes
app.use('/api/events', require('./routes/events'));
app.use('/api/markets', require('./routes/markets'));
app.use('/api/results', require('./routes/results'));
app.use('/api/users', require('./routes/users'));
app.use('/api/templates', require('./routes/templates'));

// 404 handler
app.use('*', (req, res) => {
  res.status(404).json({ error: 'Route not found' });
});

// Error handler
app.use((err, req, res, next) => {
  console.error(err);
  res.status(500).json({ error: 'Something went wrong' });
});

module.exports = app;