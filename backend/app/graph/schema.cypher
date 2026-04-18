CREATE CONSTRAINT user_id IF NOT EXISTS
FOR (u:User) REQUIRE u.id IS UNIQUE;

CREATE CONSTRAINT agent_id IF NOT EXISTS
FOR (a:Agent) REQUIRE a.id IS UNIQUE;

CREATE CONSTRAINT conversation_id IF NOT EXISTS
FOR (c:Conversation) REQUIRE c.id IS UNIQUE;

CREATE CONSTRAINT message_id IF NOT EXISTS
FOR (m:Message) REQUIRE m.id IS UNIQUE;

CREATE CONSTRAINT memorychunk_id IF NOT EXISTS
FOR (mc:MemoryChunk) REQUIRE mc.id IS UNIQUE;

CREATE CONSTRAINT graphentity_key IF NOT EXISTS
FOR (e:GraphEntity) REQUIRE e.key IS UNIQUE;

// Vector indexes (Neo4j 5+)
// Note: Neo4j uses 'VECTOR' index type; dimensions must match embedding size.
CREATE VECTOR INDEX message_embedding IF NOT EXISTS
FOR (m:Message) ON (m.embedding)
OPTIONS { indexConfig: { `vector.dimensions`: $vector_dim, `vector.similarity_function`: 'cosine' } };

CREATE VECTOR INDEX memory_embedding IF NOT EXISTS
FOR (mc:MemoryChunk) ON (mc.embedding)
OPTIONS { indexConfig: { `vector.dimensions`: $vector_dim, `vector.similarity_function`: 'cosine' } };

