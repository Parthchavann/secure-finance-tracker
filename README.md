# Secure Personal Finance Tracker

A comprehensive web application for secure expense tracking, budget management, and financial analytics.

## 🚀 Features

- **Secure Authentication**: OAuth2 integration with Google/GitHub + JWT
- **Transaction Management**: Track, categorize, and analyze expenses
- **Budget Tracking**: Set budgets with real-time alerts
- **Data Import/Export**: CSV/Excel bank statement import
- **Security First**: Input validation, rate limiting, encryption
- **Real-time Notifications**: Email/SMS alerts for budget overruns
- **Analytics Dashboard**: Visual insights into spending patterns

## 🛠️ Tech Stack

### Frontend
- Next.js 14 with App Router
- TypeScript
- Tailwind CSS
- Recharts for data visualization
- NextAuth.js for authentication

### Backend
- FastAPI (Python)
- SQLAlchemy ORM
- PostgreSQL database
- JWT authentication
- Alembic for migrations

### DevOps & Deployment
- Docker containerization
- GitHub Actions CI/CD
- Railway/Vercel deployment

## 📁 Project Structure

```
secure-finance-tracker/
├── frontend/                 # Next.js application
├── backend/                  # FastAPI application
├── database/                 # Database scripts and migrations
├── docker/                   # Docker configuration
├── .github/                  # GitHub Actions workflows
└── docs/                     # Documentation
```

## 🚦 Getting Started

### Prerequisites
- Node.js 18+
- Python 3.9+
- PostgreSQL 14+
- Docker (optional)

### Installation

1. Clone the repository
```bash
git clone https://github.com/Parthchavann/secure-finance-tracker.git
cd secure-finance-tracker
```

2. Set up the frontend
```bash
cd frontend
npm install
```

3. Set up the backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

4. Configure environment variables (see `.env.example` files)

5. Run database migrations
```bash
cd backend
alembic upgrade head
```

6. Start the development servers
```bash
# Terminal 1 - Backend
cd backend
uvicorn main:app --reload

# Terminal 2 - Frontend
cd frontend
npm run dev
```

## 🔒 Security Features

- Input validation and sanitization
- SQL injection prevention
- XSS protection
- CSRF tokens
- Rate limiting
- Secure session management
- Data encryption at rest
- Secure file upload handling

## 📊 Development Progress

- [x] Project initialization
- [ ] Authentication system
- [ ] Transaction management
- [ ] Budget tracking
- [ ] Data import/export
- [ ] Security implementation
- [ ] Testing suite
- [ ] Deployment setup

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.