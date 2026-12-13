#!/bin/sh
set -eu

: "${PG_SENHA_CADASTRO:?gere a palavra-passe de cadastro no ficheiro .env}"
psql -v ON_ERROR_STOP=1 -U "${POSTGRES_USER:-postgres}" -d "$POSTGRES_DB" <<'SQL'
BEGIN;
SET LOCAL log_statement = 'none';
\getenv senha PG_SENHA_CADASTRO
SELECT 'CREATE ROLE gs_cadastro LOGIN' WHERE NOT EXISTS (
    SELECT FROM pg_roles WHERE rolname = 'gs_cadastro'
) \gexec
ALTER ROLE gs_cadastro PASSWORD :'senha';
ALTER ROLE gs_cadastro SET log_parameter_max_length = 0;

CREATE SEQUENCE IF NOT EXISTS public.contas_cadastro_seq MINVALUE 3000 MAXVALUE 9999 NO CYCLE;

CREATE OR REPLACE FUNCTION public.cadastrar_cliente(
    login text, nome_cliente text, regiao_cliente text, hash text
) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    conta text;
BEGIN
    IF regiao_cliente NOT IN ('EU', 'US')
       OR login !~ ('^[a-z][a-z0-9_-]{2,23}[.]' || lower(regiao_cliente) || '$') THEN
        RAISE EXCEPTION 'Identificador regional inválido' USING ERRCODE = 'check_violation';
    END IF;
    INSERT INTO public.utilizadores (id, nome, regiao, hash_palavra_passe)
    VALUES (login, nome_cliente, regiao_cliente, hash);
    LOOP
        conta := regiao_cliente || '-' || nextval('public.contas_cadastro_seq')::text;
        INSERT INTO public.contas (id, titular, saldo_centimos) VALUES (conta, login, 0)
        ON CONFLICT (id) DO NOTHING;
        IF FOUND THEN
            RETURN conta;
        END IF;
    END LOOP;
END;
$$;
REVOKE ALL ON FUNCTION public.cadastrar_cliente(text, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.cadastrar_cliente(text, text, text, text) TO gs_cadastro;
COMMIT;
SQL
