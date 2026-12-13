-- Migracao 02 (no Europa): restricao do fragmento.
-- O no Europa so aceita utilizadores e contas europeias.
ALTER TABLE utilizadores ADD CONSTRAINT fragmento_europa CHECK (regiao = 'EU');
ALTER TABLE contas ADD CONSTRAINT fragmento_europa CHECK (id LIKE 'EU-%');
