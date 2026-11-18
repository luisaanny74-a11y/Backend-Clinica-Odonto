-- ============================================================================
-- Backup do banco `clinica_odonto` (estrutura + dados de demonstração)
-- Sistema de Prontuário Odontológico - UNINASSAU
--
-- Restaurar:   mysql -u root -p < clinica_odonto_backup.sql
-- Contém: 19 tabelas relacionadas (PK/FK), catálogos, especialidade Semiologia,
-- contas de teste (senhas em README) e pacientes/atendimentos/fichas de exemplo.
-- A tabela `alembic_version` já está em 0002 (compatível com `flask db upgrade`).
-- ============================================================================

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `clinica_odonto` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci */;

USE `clinica_odonto`;
DROP TABLE IF EXISTS `alembic_version`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `alembic_version` (
  `version_num` varchar(32) NOT NULL,
  PRIMARY KEY (`version_num`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `alembic_version` DISABLE KEYS */;
INSERT INTO `alembic_version` VALUES ('0002');
/*!40000 ALTER TABLE `alembic_version` ENABLE KEYS */;
DROP TABLE IF EXISTS `alergias`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `alergias` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `paciente_id` int(11) NOT NULL,
  `tipo` enum('MEDICAMENTO','ANESTESICO','ALIMENTO','MATERIAL','OUTRA') NOT NULL,
  `agente` varchar(150) NOT NULL,
  `reacao` text DEFAULT NULL,
  `ativa` tinyint(1) NOT NULL,
  `criado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `paciente_id` (`paciente_id`),
  CONSTRAINT `alergias_ibfk_1` FOREIGN KEY (`paciente_id`) REFERENCES `pacientes` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `alergias` DISABLE KEYS */;
INSERT INTO `alergias` VALUES (1,1,'ANESTESICO','Lidocaína','Urticária',1,'2026-11-12 10:33:04');
/*!40000 ALTER TABLE `alergias` ENABLE KEYS */;
DROP TABLE IF EXISTS `aprovacoes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `aprovacoes` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `ficha_id` int(11) NOT NULL,
  `professor_id` int(11) NOT NULL,
  `decisao` enum('APROVADA','CORRECAO_SOLICITADA') NOT NULL,
  `observacao` text DEFAULT NULL,
  `criado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ficha_id` (`ficha_id`),
  KEY `professor_id` (`professor_id`),
  CONSTRAINT `aprovacoes_ibfk_1` FOREIGN KEY (`ficha_id`) REFERENCES `fichas` (`id`),
  CONSTRAINT `aprovacoes_ibfk_2` FOREIGN KEY (`professor_id`) REFERENCES `usuarios` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `aprovacoes` DISABLE KEYS */;
INSERT INTO `aprovacoes` VALUES (1,1,2,'CORRECAO_SOLICITADA','Detalhar melhor a história da doença atual.','2026-11-12 10:33:04');
INSERT INTO `aprovacoes` VALUES (2,1,2,'APROVADA',NULL,'2026-11-12 10:33:04');
/*!40000 ALTER TABLE `aprovacoes` ENABLE KEYS */;
DROP TABLE IF EXISTS `atendimentos`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `atendimentos` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `prontuario_id` int(11) NOT NULL,
  `especialidade_id` int(11) NOT NULL,
  `aluno_id` int(11) NOT NULL,
  `iniciado_em` datetime NOT NULL,
  `finalizado_em` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `aluno_id` (`aluno_id`),
  KEY `especialidade_id` (`especialidade_id`),
  KEY `prontuario_id` (`prontuario_id`),
  CONSTRAINT `atendimentos_ibfk_1` FOREIGN KEY (`aluno_id`) REFERENCES `usuarios` (`id`),
  CONSTRAINT `atendimentos_ibfk_2` FOREIGN KEY (`especialidade_id`) REFERENCES `especialidades` (`id`),
  CONSTRAINT `atendimentos_ibfk_3` FOREIGN KEY (`prontuario_id`) REFERENCES `prontuarios` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `atendimentos` DISABLE KEYS */;
INSERT INTO `atendimentos` VALUES (1,1,1,1,'2026-11-12 10:33:04',NULL);
INSERT INTO `atendimentos` VALUES (2,2,1,1,'2026-11-12 10:33:04',NULL);
INSERT INTO `atendimentos` VALUES (3,3,1,1,'2026-11-12 10:33:04',NULL);
/*!40000 ALTER TABLE `atendimentos` ENABLE KEYS */;
DROP TABLE IF EXISTS `condicoes_medicas`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `condicoes_medicas` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nome` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `nome` (`nome`)
) ENGINE=InnoDB AUTO_INCREMENT=16 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `condicoes_medicas` DISABLE KEYS */;
INSERT INTO `condicoes_medicas` VALUES (4,'Asma');
INSERT INTO `condicoes_medicas` VALUES (14,'Câncer');
INSERT INTO `condicoes_medicas` VALUES (3,'Cardiopatia');
INSERT INTO `condicoes_medicas` VALUES (1,'Diabetes');
INSERT INTO `condicoes_medicas` VALUES (10,'Distúrbio de coagulação');
INSERT INTO `condicoes_medicas` VALUES (9,'Doença renal');
INSERT INTO `condicoes_medicas` VALUES (5,'Epilepsia');
INSERT INTO `condicoes_medicas` VALUES (15,'Febre reumática');
INSERT INTO `condicoes_medicas` VALUES (11,'Gestante');
INSERT INTO `condicoes_medicas` VALUES (6,'Hepatite');
INSERT INTO `condicoes_medicas` VALUES (2,'Hipertensão arterial');
INSERT INTO `condicoes_medicas` VALUES (7,'HIV/AIDS');
INSERT INTO `condicoes_medicas` VALUES (12,'Lactante');
INSERT INTO `condicoes_medicas` VALUES (13,'Osteoporose');
INSERT INTO `condicoes_medicas` VALUES (8,'Tuberculose');
/*!40000 ALTER TABLE `condicoes_medicas` ENABLE KEYS */;
DROP TABLE IF EXISTS `condicoes_odontologicas`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `condicoes_odontologicas` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `codigo` varchar(50) NOT NULL,
  `nome` varchar(150) NOT NULL,
  `ativo` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `codigo` (`codigo`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `condicoes_odontologicas` DISABLE KEYS */;
INSERT INTO `condicoes_odontologicas` VALUES (1,'HIGIDO','Hígido',1);
INSERT INTO `condicoes_odontologicas` VALUES (2,'CARIE','Cárie',1);
INSERT INTO `condicoes_odontologicas` VALUES (3,'RESTAURACAO','Restauração',1);
INSERT INTO `condicoes_odontologicas` VALUES (4,'AUSENTE','Ausente',1);
INSERT INTO `condicoes_odontologicas` VALUES (5,'EXTRACAO_INDICADA','Extração indicada',1);
INSERT INTO `condicoes_odontologicas` VALUES (6,'COROA','Coroa protética',1);
INSERT INTO `condicoes_odontologicas` VALUES (7,'IMPLANTE','Implante',1);
INSERT INTO `condicoes_odontologicas` VALUES (8,'ENDODONTIA','Tratamento endodôntico',1);
INSERT INTO `condicoes_odontologicas` VALUES (9,'FRATURA','Fratura',1);
INSERT INTO `condicoes_odontologicas` VALUES (10,'SELANTE','Selante',1);
INSERT INTO `condicoes_odontologicas` VALUES (11,'RAIZ_RESIDUAL','Raiz residual',1);
INSERT INTO `condicoes_odontologicas` VALUES (12,'NAO_ERUPCIONADO','Não erupcionado',1);
INSERT INTO `condicoes_odontologicas` VALUES (13,'PROTESE','Prótese',1);
INSERT INTO `condicoes_odontologicas` VALUES (14,'MANCHA_BRANCA','Mancha branca',1);
/*!40000 ALTER TABLE `condicoes_odontologicas` ENABLE KEYS */;
DROP TABLE IF EXISTS `especialidades`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `especialidades` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nome` varchar(100) NOT NULL,
  `ativo` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `nome` (`nome`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `especialidades` DISABLE KEYS */;
INSERT INTO `especialidades` VALUES (1,'Semiologia',1);
/*!40000 ALTER TABLE `especialidades` ENABLE KEYS */;
DROP TABLE IF EXISTS `fichas`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `fichas` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `atendimento_id` int(11) NOT NULL,
  `tipo` varchar(50) NOT NULL,
  `status` enum('RASCUNHO','AGUARDANDO_APROVACAO','CORRECAO_SOLICITADA','APROVADA') NOT NULL,
  `versao` int(11) NOT NULL,
  `criada_em` datetime NOT NULL,
  `enviada_em` datetime DEFAULT NULL,
  `aprovada_em` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `atendimento_id` (`atendimento_id`),
  CONSTRAINT `fichas_ibfk_1` FOREIGN KEY (`atendimento_id`) REFERENCES `atendimentos` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `fichas` DISABLE KEYS */;
INSERT INTO `fichas` VALUES (1,1,'SEMIOLOGIA','APROVADA',2,'2026-11-12 10:33:04','2026-11-12 10:33:04','2026-11-12 10:33:04');
INSERT INTO `fichas` VALUES (2,2,'SEMIOLOGIA','AGUARDANDO_APROVACAO',1,'2026-11-12 10:33:04','2026-11-12 10:33:04',NULL);
INSERT INTO `fichas` VALUES (3,3,'SEMIOLOGIA','RASCUNHO',1,'2026-11-12 10:33:04',NULL,NULL);
/*!40000 ALTER TABLE `fichas` ENABLE KEYS */;
DROP TABLE IF EXISTS `fichas_semiologia`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `fichas_semiologia` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `ficha_id` int(11) NOT NULL,
  `queixa_principal` text DEFAULT NULL,
  `historia_doenca_atual` text DEFAULT NULL,
  `antecedentes_familiares` text DEFAULT NULL,
  `observacoes_gerais` text DEFAULT NULL,
  `diagnostico` text DEFAULT NULL,
  `plano_tratamento` text DEFAULT NULL,
  `necessita_encaminhamento` tinyint(1) DEFAULT NULL,
  `especialidade_encaminhamento_id` int(11) DEFAULT NULL,
  `motivo_encaminhamento` text DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ficha_id` (`ficha_id`),
  KEY `especialidade_encaminhamento_id` (`especialidade_encaminhamento_id`),
  CONSTRAINT `fichas_semiologia_ibfk_1` FOREIGN KEY (`especialidade_encaminhamento_id`) REFERENCES `especialidades` (`id`),
  CONSTRAINT `fichas_semiologia_ibfk_2` FOREIGN KEY (`ficha_id`) REFERENCES `fichas` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `fichas_semiologia` DISABLE KEYS */;
INSERT INTO `fichas_semiologia` VALUES (1,1,'Dor na região inferior esquerda','Paciente relata dor há cinco dias, piora ao mastigar.',NULL,NULL,'Pulpite reversível','Restauração em resina composta',0,NULL,NULL);
INSERT INTO `fichas_semiologia` VALUES (2,2,'Sangramento gengival ao escovar',NULL,NULL,NULL,NULL,NULL,0,NULL,NULL);
INSERT INTO `fichas_semiologia` VALUES (3,3,'Avaliação de rotina',NULL,NULL,NULL,NULL,NULL,0,NULL,NULL);
/*!40000 ALTER TABLE `fichas_semiologia` ENABLE KEYS */;
DROP TABLE IF EXISTS `historico_status_ficha`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `historico_status_ficha` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `ficha_id` int(11) NOT NULL,
  `status_anterior` varchar(50) DEFAULT NULL,
  `status_novo` varchar(50) NOT NULL,
  `usuario_id` int(11) NOT NULL,
  `criado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ficha_id` (`ficha_id`),
  KEY `usuario_id` (`usuario_id`),
  CONSTRAINT `historico_status_ficha_ibfk_1` FOREIGN KEY (`ficha_id`) REFERENCES `fichas` (`id`),
  CONSTRAINT `historico_status_ficha_ibfk_2` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `historico_status_ficha` DISABLE KEYS */;
INSERT INTO `historico_status_ficha` VALUES (1,1,NULL,'RASCUNHO',1,'2026-11-12 10:33:04');
INSERT INTO `historico_status_ficha` VALUES (2,1,'RASCUNHO','AGUARDANDO_APROVACAO',1,'2026-11-12 10:33:04');
INSERT INTO `historico_status_ficha` VALUES (3,1,'AGUARDANDO_APROVACAO','CORRECAO_SOLICITADA',2,'2026-11-12 10:33:04');
INSERT INTO `historico_status_ficha` VALUES (4,1,'CORRECAO_SOLICITADA','AGUARDANDO_APROVACAO',1,'2026-11-12 10:33:04');
INSERT INTO `historico_status_ficha` VALUES (5,1,'AGUARDANDO_APROVACAO','APROVADA',2,'2026-11-12 10:33:04');
INSERT INTO `historico_status_ficha` VALUES (6,2,NULL,'RASCUNHO',1,'2026-11-12 10:33:04');
INSERT INTO `historico_status_ficha` VALUES (7,2,'RASCUNHO','AGUARDANDO_APROVACAO',1,'2026-11-12 10:33:04');
INSERT INTO `historico_status_ficha` VALUES (8,3,NULL,'RASCUNHO',1,'2026-11-12 10:33:04');
/*!40000 ALTER TABLE `historico_status_ficha` ENABLE KEYS */;
DROP TABLE IF EXISTS `medicamentos_paciente`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `medicamentos_paciente` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `paciente_id` int(11) NOT NULL,
  `nome` varchar(150) NOT NULL,
  `dosagem` varchar(100) DEFAULT NULL,
  `frequencia` varchar(100) DEFAULT NULL,
  `observacao` text DEFAULT NULL,
  `ativo` tinyint(1) NOT NULL,
  `criado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `paciente_id` (`paciente_id`),
  CONSTRAINT `medicamentos_paciente_ibfk_1` FOREIGN KEY (`paciente_id`) REFERENCES `pacientes` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `medicamentos_paciente` DISABLE KEYS */;
INSERT INTO `medicamentos_paciente` VALUES (1,1,'Losartana','50 mg','1x ao dia',NULL,1,'2026-11-12 10:33:04');
/*!40000 ALTER TABLE `medicamentos_paciente` ENABLE KEYS */;
DROP TABLE IF EXISTS `odontograma_registros`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `odontograma_registros` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `odontograma_id` int(11) NOT NULL,
  `atendimento_id` int(11) NOT NULL,
  `numero_dente` int(11) NOT NULL,
  `face` enum('VESTIBULAR','LINGUAL','PALATINA','MESIAL','DISTAL','OCLUSAL','INCISAL','DENTE_INTEIRO') NOT NULL,
  `condicao_id` int(11) NOT NULL,
  `observacao` text DEFAULT NULL,
  `registrado_por` int(11) NOT NULL,
  `registrado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `atendimento_id` (`atendimento_id`),
  KEY `condicao_id` (`condicao_id`),
  KEY `odontograma_id` (`odontograma_id`),
  KEY `registrado_por` (`registrado_por`),
  CONSTRAINT `odontograma_registros_ibfk_1` FOREIGN KEY (`atendimento_id`) REFERENCES `atendimentos` (`id`),
  CONSTRAINT `odontograma_registros_ibfk_2` FOREIGN KEY (`condicao_id`) REFERENCES `condicoes_odontologicas` (`id`),
  CONSTRAINT `odontograma_registros_ibfk_3` FOREIGN KEY (`odontograma_id`) REFERENCES `odontogramas` (`id`),
  CONSTRAINT `odontograma_registros_ibfk_4` FOREIGN KEY (`registrado_por`) REFERENCES `usuarios` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `odontograma_registros` DISABLE KEYS */;
INSERT INTO `odontograma_registros` VALUES (1,1,1,36,'OCLUSAL',2,'Cárie oclusal profunda',1,'2026-11-12 10:33:04');
/*!40000 ALTER TABLE `odontograma_registros` ENABLE KEYS */;
DROP TABLE IF EXISTS `odontogramas`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `odontogramas` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `prontuario_id` int(11) NOT NULL,
  `criado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `prontuario_id` (`prontuario_id`),
  CONSTRAINT `odontogramas_ibfk_1` FOREIGN KEY (`prontuario_id`) REFERENCES `prontuarios` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `odontogramas` DISABLE KEYS */;
INSERT INTO `odontogramas` VALUES (1,1,'2026-11-12 10:33:04');
/*!40000 ALTER TABLE `odontogramas` ENABLE KEYS */;
DROP TABLE IF EXISTS `paciente_condicoes_medicas`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `paciente_condicoes_medicas` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `paciente_id` int(11) NOT NULL,
  `condicao_id` int(11) NOT NULL,
  `ativo` tinyint(1) NOT NULL,
  `observacao` text DEFAULT NULL,
  `registrado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `condicao_id` (`condicao_id`),
  KEY `paciente_id` (`paciente_id`),
  CONSTRAINT `paciente_condicoes_medicas_ibfk_1` FOREIGN KEY (`condicao_id`) REFERENCES `condicoes_medicas` (`id`),
  CONSTRAINT `paciente_condicoes_medicas_ibfk_2` FOREIGN KEY (`paciente_id`) REFERENCES `pacientes` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `paciente_condicoes_medicas` DISABLE KEYS */;
INSERT INTO `paciente_condicoes_medicas` VALUES (1,1,2,1,'Controlada','2026-11-12 10:33:04');
/*!40000 ALTER TABLE `paciente_condicoes_medicas` ENABLE KEYS */;
DROP TABLE IF EXISTS `pacientes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `pacientes` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nome_completo` varchar(150) NOT NULL,
  `cpf` varchar(11) DEFAULT NULL,
  `rg` varchar(30) DEFAULT NULL,
  `data_nascimento` date DEFAULT NULL,
  `sexo` varchar(30) DEFAULT NULL,
  `estado_civil` varchar(30) DEFAULT NULL,
  `etnia` varchar(50) DEFAULT NULL,
  `naturalidade` varchar(100) DEFAULT NULL,
  `endereco` varchar(255) DEFAULT NULL,
  `cep` varchar(8) DEFAULT NULL,
  `uf` varchar(2) DEFAULT NULL,
  `telefone` varchar(20) DEFAULT NULL,
  `celular` varchar(20) DEFAULT NULL,
  `profissao` varchar(100) DEFAULT NULL,
  `escolaridade` varchar(100) DEFAULT NULL,
  `criado_em` datetime NOT NULL,
  `atualizado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_pacientes_cpf` (`cpf`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `pacientes` DISABLE KEYS */;
INSERT INTO `pacientes` VALUES (1,'Maria Oliveira','52998224725','MG123456','1995-04-12','Feminino',NULL,NULL,NULL,NULL,NULL,NULL,NULL,'31999998888',NULL,NULL,'2026-11-12 10:33:04','2026-11-12 10:33:04');
INSERT INTO `pacientes` VALUES (2,'João Pereira da Silva','11144477735',NULL,'1980-09-30','Masculino',NULL,NULL,NULL,NULL,NULL,NULL,NULL,'83988887777',NULL,NULL,'2026-11-12 10:33:04','2026-11-12 10:33:04');
INSERT INTO `pacientes` VALUES (3,'Ana Beatriz Souza','39053344705',NULL,'2001-01-20','Feminino',NULL,NULL,NULL,NULL,NULL,NULL,NULL,'83977776666',NULL,NULL,'2026-11-12 10:33:04','2026-11-12 10:33:04');
/*!40000 ALTER TABLE `pacientes` ENABLE KEYS */;
DROP TABLE IF EXISTS `prontuarios`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `prontuarios` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `paciente_id` int(11) NOT NULL,
  `criado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `paciente_id` (`paciente_id`),
  CONSTRAINT `prontuarios_ibfk_1` FOREIGN KEY (`paciente_id`) REFERENCES `pacientes` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `prontuarios` DISABLE KEYS */;
INSERT INTO `prontuarios` VALUES (1,1,'2026-11-12 10:33:04');
INSERT INTO `prontuarios` VALUES (2,2,'2026-11-12 10:33:04');
INSERT INTO `prontuarios` VALUES (3,3,'2026-11-12 10:33:04');
/*!40000 ALTER TABLE `prontuarios` ENABLE KEYS */;
DROP TABLE IF EXISTS `recuperacoes_senha`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `recuperacoes_senha` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `usuario_id` int(11) NOT NULL,
  `codigo_hash` varchar(64) NOT NULL,
  `expira_em` datetime NOT NULL,
  `tentativas` int(11) NOT NULL,
  `usado_em` datetime DEFAULT NULL,
  `criado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_recuperacoes_senha_usuario_id` (`usuario_id`),
  CONSTRAINT `recuperacoes_senha_ibfk_1` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `recuperacoes_senha` DISABLE KEYS */;
/*!40000 ALTER TABLE `recuperacoes_senha` ENABLE KEYS */;
DROP TABLE IF EXISTS `sinais_vitais`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `sinais_vitais` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `atendimento_id` int(11) NOT NULL,
  `pressao_sistolica` int(11) DEFAULT NULL,
  `pressao_diastolica` int(11) DEFAULT NULL,
  `pulso` int(11) DEFAULT NULL,
  `frequencia_respiratoria` int(11) DEFAULT NULL,
  `temperatura` decimal(4,1) DEFAULT NULL,
  `peso` decimal(5,2) DEFAULT NULL,
  `altura` decimal(4,2) DEFAULT NULL,
  `glicemia` decimal(6,2) DEFAULT NULL,
  `registrado_por` int(11) NOT NULL,
  `registrado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `atendimento_id` (`atendimento_id`),
  KEY `registrado_por` (`registrado_por`),
  CONSTRAINT `sinais_vitais_ibfk_1` FOREIGN KEY (`atendimento_id`) REFERENCES `atendimentos` (`id`),
  CONSTRAINT `sinais_vitais_ibfk_2` FOREIGN KEY (`registrado_por`) REFERENCES `usuarios` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `sinais_vitais` DISABLE KEYS */;
INSERT INTO `sinais_vitais` VALUES (1,1,120,80,72,16,36.5,68.50,1.65,95.00,1,'2026-11-12 10:33:04');
/*!40000 ALTER TABLE `sinais_vitais` ENABLE KEYS */;
DROP TABLE IF EXISTS `tokens_revogados`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `tokens_revogados` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `jti` varchar(64) NOT NULL,
  `usuario_id` int(11) NOT NULL,
  `expira_em` datetime NOT NULL,
  `revogado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `jti` (`jti`),
  KEY `usuario_id` (`usuario_id`),
  KEY `ix_tokens_revogados_expira_em` (`expira_em`),
  CONSTRAINT `tokens_revogados_ibfk_1` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `tokens_revogados` DISABLE KEYS */;
/*!40000 ALTER TABLE `tokens_revogados` ENABLE KEYS */;
DROP TABLE IF EXISTS `usuarios`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `usuarios` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nome` varchar(150) NOT NULL,
  `email` varchar(150) NOT NULL,
  `senha_hash` varchar(255) NOT NULL,
  `matricula` varchar(30) DEFAULT NULL,
  `perfil` enum('ALUNO','PROFESSOR','ADMIN','RECEPCAO') NOT NULL,
  `ativo` tinyint(1) NOT NULL,
  `criado_em` datetime NOT NULL,
  `atualizado_em` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_usuarios_email` (`email`),
  UNIQUE KEY `matricula` (`matricula`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `usuarios` DISABLE KEYS */;
INSERT INTO `usuarios` VALUES (1,'Aluno de Teste','aluno@uninassau.edu.br','$2b$12$RHfbeZeEee5vLYMv.4NY2OlXDzI5kWzfdKZLCw.XbDGbDqVasZ7ta','TESTE-ALUNO','ALUNO',1,'2026-11-12 10:33:01','2026-11-12 10:33:01');
INSERT INTO `usuarios` VALUES (2,'Professor de Teste','professor@uninassau.edu.br','$2b$12$9gN2IDL8kvgt3zoh/j.udu7lO4BwqUr17zGgoypvoI1Z4huKdXc8y','TESTE-PROF','PROFESSOR',1,'2026-11-12 10:33:01','2026-11-12 10:33:01');
INSERT INTO `usuarios` VALUES (3,'Recepção de Teste','recepcao@uninassau.edu.br','$2b$12$1Q1YNhJiZ8G4lrRjyTJWPOTScCbO.oaPME2hZ4RWAJWOYljsMWrB.','TESTE-REC','RECEPCAO',1,'2026-11-12 10:33:01','2026-11-12 10:33:01');
INSERT INTO `usuarios` VALUES (4,'Admin de Teste','admin@uninassau.edu.br','$2b$12$eDwFRjyxTCpJAD37sX3Q6uOnkliOWvddae9j8roNDpiFOlXUGaE9u','TESTE-ADMIN','ADMIN',1,'2026-11-12 10:33:01','2026-11-12 10:33:01');
INSERT INTO `usuarios` VALUES (5,'Coordenadora de Teste','coordenadora@uninassau.edu.br','$2b$12$L9vlpAtpa2JlZKSMtqNlEOcM0DgH8SKErO6J.0HxeRWl5nK9CJ7qa','TESTE-COORDENADORA','ADMIN',1,'2026-11-12 10:33:02','2026-11-12 10:33:02');
INSERT INTO `usuarios` VALUES (6,'Coordenadora Admin de Teste','coordenadora.admin@uninassau.edu.br','$2b$12$0AU4F2Dnlpe6WQ1ICbt3gOhx.e3UZAcF63p7yo1IHJB/iAt1/zFi2','TESTE-COORD','ADMIN',1,'2026-11-12 10:33:02','2026-11-12 10:33:02');
INSERT INTO `usuarios` VALUES (7,'Aluno Aguardando Ativação','pendente@uninassau.edu.br','$2b$12$Sp92xGmUUbj5QsbqWhcR1ulFVNeuDJUlIn7UCn7H/l7eQ2yYIsak2','PEND-001','ALUNO',0,'2026-11-12 10:33:04','2026-11-12 10:33:04');
/*!40000 ALTER TABLE `usuarios` ENABLE KEYS */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

