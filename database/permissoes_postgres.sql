-- Executar no banco já migrado, com o proprietário das tabelas e -v papel=estoque_app.
-- O papel da aplicação é criado separadamente e não deve ser dono do esquema.
BEGIN;
REVOKE ALL ON usuarios, medicamentos, lotes, movimentacoes, categorias_itens, locais_destino,
    auditoria_acessos, confirmacoes_cadastro FROM :"papel";
REVOKE ALL ON SEQUENCE
    usuarios_id_seq, medicamentos_id_seq, lotes_id_seq, movimentacoes_id_seq,
    categorias_itens_id_seq, locais_destino_id_seq, auditoria_acessos_id_seq
    FROM :"papel";
GRANT USAGE ON SCHEMA public TO :"papel";
GRANT SELECT ON usuarios, medicamentos, lotes, movimentacoes, categorias_itens, locais_destino TO :"papel";
GRANT INSERT ON usuarios, medicamentos, lotes, movimentacoes, categorias_itens, locais_destino TO :"papel";
GRANT UPDATE (funcao, ativo) ON usuarios TO :"papel";
GRANT UPDATE, DELETE ON medicamentos TO :"papel";
GRANT UPDATE (quantidade) ON lotes TO :"papel";
GRANT UPDATE (ativo) ON categorias_itens, locais_destino TO :"papel";
GRANT INSERT ON auditoria_acessos TO :"papel";
GRANT SELECT (id) ON auditoria_acessos TO :"papel";
GRANT SELECT, INSERT, UPDATE, DELETE ON confirmacoes_cadastro TO :"papel";
GRANT USAGE ON SEQUENCE
    usuarios_id_seq, medicamentos_id_seq, lotes_id_seq, movimentacoes_id_seq,
    categorias_itens_id_seq, locais_destino_id_seq, auditoria_acessos_id_seq
    TO :"papel";
COMMIT;
