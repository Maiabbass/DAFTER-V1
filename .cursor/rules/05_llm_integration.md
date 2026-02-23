# LLM Integration and Extensibility Guidelines

## Analysis Service Architecture
- Create clean service layer interface for report analysis
- Implement placeholder heuristic analysis initially
- Design for easy LLM provider integration later
- Service accepts report data DTOs and returns analysis objects

## Analysis Response Format
```python
{
    "summary": ["bullet point 1 in Arabic", "bullet point 2 in Arabic"],
    "highlights": [
        "Revenue down 10% vs prior period",
        "High supplier balance X",
        "Negative cash flow detected"
    ],
    "recommendations_placeholder": []  # For future LLM integration
}
```

## Heuristic Rules (Placeholder Implementation)
- Compare current period vs previous period metrics
- Flag negative cash flow situations
- Identify large single expenses (outliers)
- Highlight large outstanding receivables/payables
- Detect unusual account balance changes
- All analysis text in Arabic

## LLM Integration Readiness
- Service interface designed for API key-driven LLM providers
- Clear DTO formats documented for LLM endpoints
- Configuration settings for LLM provider selection
- Fallback to heuristics if LLM service unavailable
- Response format standardized for UI consumption

## Documentation Requirements
- Document exact LLM integration steps in README
- Provide example API endpoint configurations
- Document expected request/response formats
- Include troubleshooting guide for LLM integration
- Maintain backward compatibility with heuristics

## UI Integration
- "Analyze Report" button on all report pages
- Professional display of analysis results
- Loading states during analysis
- Error handling for analysis failures
- Results displayed in Arabic with proper formatting

## Future Extensibility
- Service layer designed for multiple analysis providers
- Configuration-driven provider selection
- A/B testing capability between heuristics and LLM
- Analysis result caching for performance
- Audit logging of analysis requests and results
