-- Migracao 02 (no America): restricao do fragmento.
-- O no America so aceita utilizadores e contas americanas.
ALTER TABLE utilizadores ADD CONSTRAINT fragmento_america CHECK (regiao = 'US');
ALTER TABLE contas ADD CONSTRAINT fragmento_america CHECK (id LIKE 'US-%');
