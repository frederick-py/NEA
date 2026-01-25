# E-Bike Configurator - NEA Project

A Flask-based web application for building custom e-bikes with real-time price calculation, compatibility checking, and build management.

## Features

### Core Functionality
- **Interactive Build Configurator**: Step-by-step selection of frame, battery, kit, and accessories
- **Real-time Price Calculation**: Dynamic total price updates with validated calculations
- **Build Management**: Save, load, edit, and delete custom builds
- **Firebase Authentication**: Secure email/password authentication with email verification
- **Forgot Password**: Password reset functionality via email

### Advanced Algorithms (NEA Requirements)
1. **Search Algorithm**: Case-insensitive substring search across product fields
2. **Filter Algorithm**: Price range filtering with min/max bounds
3. **Sort Algorithm**: Multi-field sorting (price, name, brand) using Timsort
4. **Compatibility Checker**: Voltage matching algorithm for battery-kit validation
5. **Recommendation Algorithm**: Suggests compatible kits based on battery voltage
6. **Price Calculator**: Validates and calculates build totals with error handling
7. **Validation Algorithm**: Input sanitization and format validation

### Data Management
- **SQLite Database**: Normalized schema with 16 tables
- **Data Migration**: CSV-to-database conversion tool
- **Hybrid System**: Backwards compatibility during transition

## Project Structure

```
NEA/
├── Web Page/
│   ├── app.py                  # Main Flask application
│   ├── database.py             # Database schema and connections
│   ├── algorithms.py           # Search, sort, filter, compatibility algorithms
│   ├── validation.py           # Input validation and sanitization
│   ├── migrate_data.py         # CSV to SQLite migration script
│   ├── requirements.txt        # Python dependencies
│   ├── .env.example            # Environment variables template
│   ├── ebike.db                # SQLite database
│   ├── saved_builds.json       # User-saved builds
│   │
│   ├── static/
│   │   └── ProductImages/      # Product images and fonts
│   │
│   ├── templates/
│   │   ├── index.html          # Homepage with featured builds
│   │   ├── create-page2.html   # Main configurator interface
│   │   ├── my-builds.html      # Saved builds management
│   │   ├── login-page.html     # Authentication pages
│   │   ├── checkout.html       # Shopping cart and checkout
│   │   └── contact.html        # Contact information
│   │
│   └── CSV files/              # Original product data
│
└── Database/
    └── Extraction Files/       # Data extraction utilities
```

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- Git (for version control)

### Installation Steps

1. **Clone the repository** (once pushed to GitHub):
```powershell
git clone <your-repo-url>
cd NEA
```

2. **Create virtual environment**:
```powershell
cd "Web Page"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. **Install dependencies**:
```powershell
pip install -r requirements.txt
```

4. **Set up environment variables**:
```powershell
# Copy example file
copy .env.example .env

# Edit .env and add your values:
# - SECRET_KEY: Generate with: python -c "import secrets; print(secrets.token_hex(32))"
# - FIREBASE_API_KEY: Your Firebase API key
# - FIREBASE_AUTH_DOMAIN: Your Firebase auth domain
# - FIREBASE_PROJECT_ID: Your Firebase project ID
```

5. **Initialize database** (if not exists):
```powershell
python migrate_data.py
```

6. **Run the application**:
```powershell
python app.py
```

7. **Access the application**:
Open browser to `http://127.0.0.1:8000/`

## API Endpoints

### Search
```
GET /api/search?q=<query>&category=<frames|batteries|kits>
```
Returns products matching search term.

### Filter & Sort
```
GET /api/filter?category=<category>&min_price=<float>&max_price=<float>&sort_by=<field>&order=<asc|desc>
```
Returns filtered and sorted products.

### Compatibility Check
```
POST /api/compatibility
Body: {"battery_id": 1, "kit_id": 2}
```
Returns voltage compatibility between battery and kit.

### Recommendations
```
POST /api/recommend
Body: {"battery_id": 1}
```
Returns compatible kits for selected battery.

### Price Calculator
```
POST /api/calculate-price
Body: {
  "frame_price": "500",
  "battery_price": "300",
  "kit_price": "400",
  "extras_prices": ["50", "75"]
}
```
Returns validated total price with subtotals.

## Database Schema

### Main Tables
- **frames**: E-bike frames with specifications
- **batteries**: Batteries with voltage and BMS ratings
- **kits**: Motor kits with power and controller specs
- **brakes**: Brake systems
- **torque_arms**: Torque arm components
- **tires**: Tire options with sizes
- **surronthrottle**: Throttle components
- **seats**: Seat options
- **pegs**: Foot pegs
- **lights**: Lighting systems
- **brakerotors**: Brake rotor discs
- **forks**: Front fork options
- **grips**: Handlebar grips
- **batterybags**: Battery storage bags
- **frontplate**: Front plate components
- **saved_builds**: User-saved build configurations

## Algorithms Explained

### 1. Search Algorithm
**Purpose**: Find products matching user search terms  
**Complexity**: O(n×m) where n=products, m=search_fields  
**Method**: Case-insensitive substring matching

### 2. Filter by Price Range
**Purpose**: Narrow results by price constraints  
**Complexity**: O(n) linear traversal  
**Method**: Parse prices, compare against min/max bounds

### 3. Sort Products
**Purpose**: Order results by specified field  
**Complexity**: O(n log n) - Python's Timsort  
**Method**: Key function extracts sortable values

### 4. Compatibility Checker
**Purpose**: Validate battery-kit voltage matching  
**Complexity**: O(1) constant time  
**Method**: Extract numeric voltage, compare equality

### 5. Recommendation Algorithm
**Purpose**: Suggest compatible kits for battery  
**Complexity**: O(n) where n=total_kits  
**Method**: Filter by voltage match, sort by price

### 6. Price Calculator
**Purpose**: Calculate build total with validation  
**Complexity**: O(n) where n=price_fields  
**Method**: Parse, validate, sum with error tracking

### 7. Validation Algorithm
**Purpose**: Sanitize and validate user inputs  
**Complexity**: O(m) where m=input_length  
**Method**: Regex pattern matching, SQL injection prevention

## Security Features

- **Environment Variables**: Sensitive data in .env (not committed)
- **Input Sanitization**: XSS and SQL injection prevention
- **Email Verification**: Required before account access
- **Password Reset**: Secure token-based password recovery
- **HTTPS**: Firebase authentication over secure connection
- **Session Management**: Flask session handling

## Testing

### Manual Testing Checklist
- [ ] Frame selection displays correctly
- [ ] Battery selection updates image
- [ ] Kit selection shows third component
- [ ] Accessory dropdowns populate
- [ ] Price calculation accurate
- [ ] Save build functionality works
- [ ] Load build restores state
- [ ] Delete build removes from list
- [ ] Search filters correctly
- [ ] Price filter narrows results
- [ ] Compatibility checker warns on mismatch
- [ ] Email verification sent on registration
- [ ] Password reset email received
- [ ] Login requires verified email

### API Testing Examples
```powershell
# Search frames
curl "http://127.0.0.1:8000/api/search?q=surron&category=frames"

# Filter batteries by price
curl "http://127.0.0.1:8000/api/filter?category=batteries&min_price=200&max_price=500"

# Check compatibility
curl -X POST http://127.0.0.1:8000/api/compatibility -H "Content-Type: application/json" -d "{\"battery_id\": 1, \"kit_id\": 2}"
```

## Development Roadmap

### Completed ✓
- [x] Core configurator functionality
- [x] SQLite database implementation
- [x] Search, filter, sort algorithms
- [x] Compatibility checking
- [x] Firebase authentication
- [x] Email verification
- [x] Password reset
- [x] Input validation
- [x] Security improvements

### Future Enhancements
- [ ] Shopping cart persistence (database)
- [ ] Order history tracking
- [ ] Admin dashboard for product management
- [ ] Unit tests with pytest
- [ ] API rate limiting
- [ ] Product reviews and ratings
- [ ] Image upload for custom builds
- [ ] Export build as PDF

## NEA Assessment Criteria

### Technical Merit
- **Algorithms**: 7 distinct algorithms implemented (search, filter, sort, compatibility, recommendation, calculation, validation)
- **Data Structures**: SQLite with 16 normalized tables, JSON for builds, dictionaries/lists
- **Complexity**: Various time complexities from O(1) to O(n log n)

### Quality of Code
- **Modularity**: Separate files for database, algorithms, validation
- **Documentation**: Comprehensive docstrings, README
- **Error Handling**: Try-catch blocks, validation responses
- **Code Standards**: PEP 8 compliant, meaningful names

### User Interface
- **Usability**: Intuitive step-by-step process
- **Feedback**: Real-time price updates, compatibility warnings
- **Responsiveness**: Interactive buttons, dynamic content
- **Professional**: Consistent styling, Bebas Neue font

### Testing
- **Manual Testing**: Comprehensive checklist provided
- **API Testing**: Example curl commands
- **Error Scenarios**: Invalid inputs, missing data

## Credits

**Developer**: [Your Name]  
**Project**: AQA A-Level Computer Science NEA  
**Technologies**: Flask, SQLite, Firebase, Pandas, Python  
**Fonts**: Bebas Neue (Ryoichi Tsunekawa)

## License

Educational project for AQA A-Level Computer Science assessment.

## Contact

For questions or support, visit the contact page in the application.
