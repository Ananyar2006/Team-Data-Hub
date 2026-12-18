## Day 1 – Data collection decisions

### Data providers

I selected GitHub, Hugging Face and Stack Exchange because they provide complementary information about software repositories, AI models and technical discussions. The intended users are engineering teams monitoring external technologies relevant to their work.

### Collection approach

I used synchronous REST API requests through the Requests library. This keeps the implementation simple and manageable for one developer. Asynchronous collection may be considered if the number of providers or monitored resources increases.

### Raw data preservation

Collection and transformation are separated so that original provider records can be stored and reprocessed later.

### Failure handling

Each provider is handled independently. If one provider fails, the pipeline continues collecting from the others and records the failure.

### Assumptions and limitations

- Public technology activity does not represent internal employee productivity.
- The initial version collects a limited number of records per request.
- Complete historical coverage and distributed rate-limit coordination are outside the initial scope.
- Dashboard users will access stored data instead of triggering external API requests directly.

### Day 2 – Database, Processing and Dashboard

- Selected PostgreSQL because the application requires relational data, foreign key constraints and flexible JSON storage for external API responses.
- Stored raw and processed records separately so that data can be reprocessed without requesting the APIs again.
- Implemented database-driven collection using team-specific monitored sources.
- Collected 35 live records from seven configured sources across GitHub, Hugging Face and Stack Exchange.
- Successfully transformed all 38 stored records, including three seed records.
- Used Streamlit for a simple dashboard that can be maintained by a single developer.
- Used a separate PostgreSQL test database to protect application data during integration testing.
- Corrected two database constraints using a SQL migration after identifying missing NULL validation.
- Verified 116 automated tests with zero failures or skipped tests.

**Current limitations:** Authentication, role-based access control, personal watchlists, scheduled collection, cloud deployment and scalability validation are pending.