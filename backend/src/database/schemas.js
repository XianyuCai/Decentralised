/**
 * MongoDB Schemas for Prediction Market
 */

const mongoose = require('mongoose');
const { Schema } = mongoose;

/**
 * Event Schema
 * Represents prediction events with Oracle functionality
 */
const EventSchema = new Schema({
  eventId: {
    type: Number,
    required: false,
    unique: true,
    sparse: true
  },
  title: {
    type: String,
    required: true,
    trim: true,
    maxlength: 200
  },
  type: {
    type: String,
    required: true,
    enum: ['weather', 'sports', 'finance'],
    trim: true
  },
  description: {
    type: String,
    required: true,
    trim: true,
    maxlength: 1000
  },
  source: {
    type: String,
    required: true,
    trim: true,
    comment: 'API source name'
  },
  apiQueryParams: {
    type: Object,
    required: true,
    comment: 'Query parameters such as location, date, etc.'
  },
  deadline: {
    type: Date,
    required: true,
    comment: 'Deadline'
  },
  marketContractAddress: {
    type: String,
    trim: true,
    comment: 'On-chain contract address'
  },
  // Oracle resolution fields
  isResolved: {
    type: Boolean,
    default: false,
    comment: 'Whether resolved'
  },
  resolvedAt: {
    type: Date,
    comment: 'Resolution time'
  },
  resolutionResult: {
    type: Boolean,
    comment: 'Resolution result'
  },
  resolutionTxHash: {
    type: String,
    trim: true,
    comment: 'Resolution transaction hash'
  },
  status: {
    type: String,
    enum: ['active', 'resolved', 'cancelled'],
    default: 'active',
    comment: 'Event status'
  }
}, {
  timestamps: true, // Adds createdAt and updatedAt
  toJSON: { virtuals: true },
  toObject: { virtuals: true }
});

// Virtual fields
EventSchema.virtual('isActive').get(function() {
  return new Date() < this.deadline;
});

EventSchema.virtual('hasEnded').get(function() {
  return new Date() >= this.deadline;
});

// Indexes for better query performance
EventSchema.index({ eventId: 1 });
EventSchema.index({ type: 1 });
EventSchema.index({ deadline: 1 });
EventSchema.index({ createdAt: -1 });

/**
 * Result Schema
 * Represents Oracle results for events
 */
const ResultSchema = new Schema({
  eventId: {
    type: Number,
    required: true,
    ref: 'Event'
  },
  fetchedAt: {
    type: Date,
    required: true,
    comment: 'Fetch time'
  },
  result: {
    type: String,
    required: true,
    enum: ['YES', 'NO', 'CANCELLED'],
    comment: 'YES / NO / CANCELLED'
  },
  status: {
    type: String,
    required: true,
    enum: ['submitted', 'pending', 'failed'],
    comment: '"submitted", "pending", "failed"'
  },
  submittedToChain: {
    type: Boolean,
    required: true,
    default: false
  }
}, {
  timestamps: true,
  toJSON: { virtuals: true },
  toObject: { virtuals: true }
});

// Virtual fields
ResultSchema.virtual('isSubmitted').get(function() {
  return this.submittedToChain === true;
});

ResultSchema.virtual('isPending').get(function() {
  return this.status === 'pending';
});

// Indexes
ResultSchema.index({ eventId: 1 });
ResultSchema.index({ status: 1 });
ResultSchema.index({ fetchedAt: -1 });
ResultSchema.index({ submittedToChain: 1 });

/**
 * User Schema
 * Represents users in the system
 */
const UserSchema = new Schema({
  address: {
    type: String,
    required: true,
    unique: true,
    trim: true,
    comment: 'Wallet address'
  },
  nickname: {
    type: String,
    required: false,
    trim: true,
    maxlength: 50
  },
  registeredAt: {
    type: Date,
    required: true,
    default: Date.now
  }
}, {
  timestamps: true,
  toJSON: { virtuals: true },
  toObject: { virtuals: true }
});

// Virtual fields
UserSchema.virtual('displayName').get(function() {
  return this.nickname || this.address.substring(0, 8) + '...';
});

// Indexes
UserSchema.index({ address: 1 });
UserSchema.index({ registeredAt: -1 });

/**
 * Market Schema (keeping for compatibility)
 * Represents prediction markets for events
 */
const MarketSchema = new Schema({
  title: {
    type: String,
    required: true,
    trim: true,
    maxlength: 200
  },
  description: {
    type: String,
    required: true,
    trim: true,
    maxlength: 1000
  },
  category: {
    type: String,
    required: true,
    enum: ['sports', 'politics', 'entertainment', 'technology', 'finance', 'weather', 'other'],
    default: 'other'
  },
  status: {
    type: String,
    required: true,
    enum: ['draft', 'active', 'ended', 'resolved', 'cancelled'],
    default: 'draft'
  },
  endDate: {
    type: Date,
    required: true
  },
  creator: {
    type: String,
    required: true,
    trim: true
  },
  eventId: {
    type: Number,
    ref: 'Event',
    required: false
  },
  options: [{
    id: String,
    title: String,
    description: String
  }],

  totalVolume: {
    type: Number,
    default: 0,
    min: 0
  },
  resolution: {
    type: String,
    trim: true
  },
  resolvedAt: {
    type: Date
  },
  odds: {
    type: Map,
    of: Number,
    default: new Map()
  },
  contractAddress: {
    type: String,
    trim: true
  },
  txHash: {
    type: String,
    trim: true
  }
}, {
  timestamps: true,
  toJSON: { virtuals: true },
  toObject: { virtuals: true }
});

// Virtual fields for Market
MarketSchema.virtual('isActive').get(function() {
  return this.status === 'active' && new Date() < this.endDate;
});

MarketSchema.virtual('isResolved').get(function() {
  return this.status === 'resolved' && this.resolution;
});

// Indexes for Market
MarketSchema.index({ category: 1, status: 1 });
MarketSchema.index({ endDate: 1 });
MarketSchema.index({ eventId: 1 });
MarketSchema.index({ createdAt: -1 });


/**
 * Template Schema
 * Represents prediction templates for Oracle functionality
 */
const TemplateSchema = new Schema({
  templateId: {
    type: String,
    required: true,
    unique: true
  },
  name: {
    type: String,
    required: true,
    trim: true
  },
  description: {
    type: String,
    trim: true
  },
  api_endpoint: {
    type: String,
    required: true,
    trim: true
  },
  api_method: {
    type: String,
    required: true,
    enum: ['GET', 'POST']
  },
  parser_type: {
    type: String,
    required: true
  },
  parser_value: {
    type: Schema.Types.Mixed
  },
  parser_path: {
    type: [String]
  },
  params_schema: {
    type: Object // Optional, parameter validation rules
  },
  question_format: {
    type: String,
    trim: true,
    comment: 'Question format template using placeholders for parameter positions'
  },
  min_duration: {
    type: Number,
    required: true,
    default: 3600,
    comment: 'Minimum duration (seconds)'
  },
  max_duration: {
    type: Number,
    required: true,
    default: 604800,
    comment: 'Maximum duration (seconds)'
  }
}, {
  timestamps: true
});

/**
 * Chain Event Schema
 * Represents events monitored from blockchain
 */
const ChainEventSchema = new Schema({
  eventId: {
    type: Number,
    required: true,
    unique: true,
    comment: 'On-chain event ID'
  },
  creator: {
    type: String,
    required: true,
    trim: true,
    comment: 'Event creator address'
  },
  marketContract: {
    type: String,
    required: true,
    trim: true,
    comment: 'Market contract address'
  },
  params: {
    type: String,
    required: true,
    comment: 'Event parameters (bytes)'
  },
  templateId: {
    type: String,
    required: true,
    comment: 'Template ID (bytes32)'
  },
  createdTime: {
    type: Date,
    required: true,
    comment: 'On-chain creation time'
  },
  endTime: {
    type: Date,
    required: true,
    comment: 'Event end time'
  },
  isActive: {
    type: Boolean,
    required: true,
    default: true,
    comment: 'Whether active'
  },
  resolved: {
    type: Boolean,
    required: true,
    default: false,
    comment: 'Whether resolved'
  },
  resolvedAt: {
    type: Date,
    comment: 'Resolution time'
  },
  resolutionTxHash: {
    type: String,
    trim: true,
    comment: 'Resolution transaction hash'
  },
  result: {
    type: Boolean,
    comment: 'Resolution result'
  }
}, {
  timestamps: true,
  toJSON: { virtuals: true },
  toObject: { virtuals: true }
});

// Virtual fields
ChainEventSchema.virtual('hasExpired').get(function() {
  return new Date() > this.endTime;
});

ChainEventSchema.virtual('isResolved').get(function() {
  return this.resolved;
});

// Indexes
ChainEventSchema.index({ eventId: 1 });
ChainEventSchema.index({ endTime: 1 });
ChainEventSchema.index({ resolved: 1 });
ChainEventSchema.index({ createdAt: -1 });



// Models
const Event = mongoose.model('Event', EventSchema);
const Result = mongoose.model('Result', ResultSchema);
const User = mongoose.model('User', UserSchema);
const Market = mongoose.model('Market', MarketSchema);
const Template = mongoose.model('Template', TemplateSchema);
const ChainEvent = mongoose.model('ChainEvent', ChainEventSchema);

// Export models and schemas
module.exports = {
  Event,
  Result,
  User,
  Market,
  EventSchema,
  ResultSchema,
  UserSchema,
  MarketSchema,
  Template,
  TemplateSchema,
  ChainEvent,
  ChainEventSchema
};