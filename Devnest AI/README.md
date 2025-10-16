# DevNest.ai 🚀

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-Latest-green.svg)](https://flask.palletsprojects.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue.svg)](https://postgresql.org)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**The Ultimate AI-Powered Platform for Developers, Students & Job Seekers**

*Empowering the next generation of developers and innovators*

</div>

## 🌟 Overview

DevNest.ai is a comprehensive, AI-powered web platform that connects developers, students, and job seekers in a unified ecosystem. Built with modern web technologies and powered by advanced AI, it provides tools for learning, collaboration, career development, and project management.

## ✨ Key Features

### 🤖 AI-Powered Assistant
- **Contextual Help**: Get personalized coding assistance, career advice, and study guidance
- **Role-Based Responses**: Tailored interactions based on user role (developer, student, job seeker)
- **Resume Analysis**: Advanced AI-powered resume review and improvement suggestions
- **Interview Preparation**: Generate custom interview questions for specific roles

### 🏪 Project Marketplace
- **Secure File Sharing**: Upload and share development projects with advanced security
- **Pricing System**: Flexible pricing options with free and paid project tiers
- **Search & Discovery**: Advanced filtering and categorization system
- **Collaboration Tools**: Real-time project collaboration features

### 📚 Smart Study Hub
- **Multi-Format Support**: Upload PDFs, documents, and integrate YouTube content
- **AI Summarization**: Automatic content analysis and study material generation
- **Progress Tracking**: XP system and learning streak monitoring
- **Personalized Learning**: Adaptive study recommendations

### 💼 Career Tracker
- **Job Application Management**: Track applications, interviews, and deadlines
- **Status Monitoring**: Visual dashboard for application progress
- **Career Guidance**: AI-powered career development advice
- **Interview Scheduling**: Integrated calendar and reminder system

### 💬 Real-Time Messaging
- **Instant Communication**: Real-time messaging with Flask-SocketIO
- **File Sharing**: Secure document and media sharing in conversations
- **Collaboration Spaces**: Project-specific communication channels
- **Notification System**: Comprehensive push and email notifications

### 💳 Payment Integration
- **Paystack Integration**: Secure payment processing for Nigerian market
- **Subscription Tiers**: Free, Pro (₦15,000/mo), Premium (₦30,000/mo)
- **Transaction Tracking**: Comprehensive payment history and analytics
- **Automated Billing**: Seamless subscription management

### 📊 Advanced Analytics
- **User Insights**: Comprehensive user behavior and engagement tracking
- **Performance Metrics**: Project success rates and learning progress
- **Revenue Analytics**: Detailed financial reporting and forecasting
- **Real-time Dashboards**: Interactive data visualization

## 🛠️ Technology Stack

### Backend
- **Framework**: Flask (Python 3.11)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Authentication**: Flask-Login with secure session management
- **Real-time**: Flask-SocketIO with Redis backend
- **AI Integration**: OpenAI GPT-4o API
- **Payments**: Paystack API integration

### Frontend
- **Template Engine**: Jinja2 with Flask
- **UI Framework**: Bootstrap 5.3.0
- **Icons**: Font Awesome 6.0.0
- **JavaScript**: Vanilla JS with modern ES6+ features
- **Styling**: Custom CSS with CSS variables and animations

### Infrastructure
- **Deployment**: Replit with auto-scaling
- **Database**: PostgreSQL with connection pooling
- **File Storage**: Secure local storage with validation
- **Background Tasks**: Celery with Redis
- **Monitoring**: Built-in analytics and logging

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 15+
- Redis (for real-time features)
- OpenAI API key
- Paystack API keys

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/your-username/devnest-ai.git
cd devnest-ai
```

2. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

Required environment variables:
```
DATABASE_URL=postgresql://username:password@localhost/devnest
OPENAI_API_KEY=your_openai_api_key
PAYSTACK_SECRET_KEY=your_paystack_secret_key
PAYSTACK_PUBLIC_KEY=your_paystack_public_key
SESSION_SECRET=your_session_secret
REDIS_URL=redis://localhost:6379
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Initialize the database**
```bash
flask db upgrade
```

5. **Start the application**
```bash
python main.py
```

Visit `http://localhost:5000` to access the application.

## 📱 User Roles & Features

### 👨‍🎓 Students
- AI-powered study assistance and content summarization
- Progress tracking with XP points and achievement system
- Collaborative study groups and peer interaction
- Career guidance and internship opportunities

### 👨‍💻 Developers
- Project marketplace for showcasing and monetizing work
- Advanced collaboration tools and version control integration
- Code review assistance and best practices guidance
- Networking with fellow developers and potential clients

### 💼 Job Seekers
- Comprehensive job application tracking system
- AI-powered resume optimization and interview preparation
- Career pathway recommendations and skill gap analysis
- Direct connection with hiring managers and recruiters

## 💰 Pricing Tiers

### 🆓 Free Plan
- Basic AI assistant (5 queries/day)
- Up to 5 projects
- Community support
- Basic analytics

### 💎 Pro Plan - ₦15,000/month
- Advanced AI features (unlimited queries)
- Unlimited projects
- Real-time collaboration
- Priority support
- Advanced analytics

### 👑 Premium Plan - ₦30,000/month
- Everything in Pro
- Custom AI training
- Advanced integrations
- 24/7 dedicated support
- White-label options

## 🏗️ Architecture

### Database Schema
```
Users ──┬── Projects
        ├── Jobs
        ├── StudySessions
        ├── ChatMessages
        ├── Transactions
        └── Collaborations

Projects ──┬── SharedFiles
           ├── Comments
           └── Activities

Messages ──── Conversations
```

### API Structure
- **RESTful Routes**: Standard CRUD operations
- **WebSocket Events**: Real-time messaging and notifications
- **AI Endpoints**: Specialized AI processing routes
- **Payment Webhooks**: Secure payment processing

## 🔒 Security Features

- **Input Validation**: Comprehensive form validation and sanitization
- **File Security**: Secure file upload with type and size validation
- **Authentication**: Session-based auth with secure password hashing
- **CSRF Protection**: Flask-WTF CSRF token validation
- **SQL Injection**: SQLAlchemy ORM prevents injection attacks
- **XSS Protection**: Template auto-escaping and CSP headers

## 🚀 Deployment

### Replit Deployment
1. Import project to Replit
2. Configure environment variables in Replit Secrets
3. Click "Run" to deploy automatically

### Manual Deployment
1. Set up PostgreSQL database
2. Configure production environment variables
3. Install dependencies: `pip install -r requirements.txt`
4. Run migrations: `flask db upgrade`
5. Start with Gunicorn: `gunicorn --bind 0.0.0.0:5000 main:app`

## 📊 Monitoring & Analytics

### Built-in Analytics
- User engagement metrics
- Feature usage statistics
- Performance monitoring
- Revenue tracking
- Error logging and reporting

### External Integrations
- Google Analytics (optional)
- Sentry for error tracking
- Redis for caching and sessions
- Celery for background tasks

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for details.

### Development Setup
1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes and test thoroughly
4. Commit your changes: `git commit -m 'Add amazing feature'`
5. Push to the branch: `git push origin feature/amazing-feature`
6. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👥 Team

**Founder & Lead Developer**
- [Israel Thompson] - Visionary Entrepreneur & AI Pioneer

## 📞 Support

- **Email**: support@devnest.ai
- **Documentation**: [docs.devnest.ai](https://docs.devnest.ai)
- **Community**: [Discord Server](https://discord.gg/devnest)
- **Issues**: [GitHub Issues](https://github.com/your-username/devnest-ai/issues)

## 🔄 Changelog

### Version 1.0.0 (2025-07-06)
- Initial release with all core features
- AI-powered assistant integration
- Real-time messaging system
- Paystack payment integration
- Advanced analytics dashboard
- File sharing and collaboration tools

---

<div align="center">

**Built with ❤️ for the developer community**

[Website](https://devnest.ai) • [Documentation](https://docs.devnest.ai) • [Community](https://discord.gg/devnest)

</div>