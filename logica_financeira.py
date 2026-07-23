import json
import os
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional

ARQUIVO_DADOS = "dados_financeiros.json"


@dataclass
class Pessoa:
    nome: str
    renda: float


@dataclass
class Gasto:
    descricao: str
    valor: float


class ControleFinanceiro:
    def __init__(self):
        self.estado_civil: str = ""
        self.pessoas: List[Pessoa] = []
        self.tipo_divisao: str = ""
        self.meses: Dict[str, Dict[str, List[dict]]] = {}
        self.mes_atual: Optional[str] = None

        self._carregar_dados()

    # ---------- Persistência ----------
    def _carregar_dados(self):
        if os.path.exists(ARQUIVO_DADOS):
            with open(ARQUIVO_DADOS, "r", encoding="utf-8") as f:
                dados = json.load(f)
                self.estado_civil = dados.get("estado_civil", "")
                self.tipo_divisao = dados.get("tipo_divisao", "")
                self.pessoas = [Pessoa(**p) for p in dados.get("pessoas", [])]
                self.meses = dados.get("meses", {})

    def _salvar_dados(self):
        dados = {
            "estado_civil": self.estado_civil,
            "tipo_divisao": self.tipo_divisao,
            "pessoas": [asdict(p) for p in self.pessoas],
            "meses": self.meses,
        }
        with open(ARQUIVO_DADOS, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)

    # ---------- Configuração inicial (renda) ----------
    def configurar_perfil(self):
        if self.pessoas:
            print("\nJá existe um perfil cadastrado:")
            for p in self.pessoas:
                print(f"  - {p.nome}: R$ {p.renda:.2f}")
            escolha = input("Deseja reconfigurar o perfil? (s/n): ").strip().lower()
            if escolha != "s":
                return

        while True:
            opcao = input("Você é (1) Solteiro ou (2) Casado? ").strip()
            if opcao == "1":
                self.estado_civil = "solteiro"
                nome = input("Digite seu nome: ").strip()
                renda = self._ler_valor("Digite sua renda mensal: R$ ")
                self.pessoas = [Pessoa(nome, renda)]
                self.tipo_divisao = ""
                break
            elif opcao == "2":
                self.estado_civil = "casado"
                nome1 = input("Nome do(a) primeiro(a) cônjuge: ").strip()
                renda1 = self._ler_valor(f"Renda mensal de {nome1}: R$ ")
                nome2 = input("Nome do(a) segundo(a) cônjuge: ").strip()
                renda2 = self._ler_valor(f"Renda mensal de {nome2}: R$ ")
                self.pessoas = [Pessoa(nome1, renda1), Pessoa(nome2, renda2)]
                self._definir_tipo_divisao()
                break
            else:
                print("Opção inválida. Digite 1 ou 2.")

        self._salvar_dados()

    def _definir_tipo_divisao(self):
        while True:
            escolha = input(
                "Como as contas serão pagas? (1) Igual para os dois "
                "(2) Proporcional ao salário: "
            ).strip()
            if escolha == "1":
                self.tipo_divisao = "igual"
                break
            elif escolha == "2":
                self.tipo_divisao = "proporcional"
                break
            else:
                print("Opção inválida. Digite 1 ou 2.")

    # ---------- Controle de meses ----------
    def selecionar_mes(self):
        while True:
            entrada = input("Digite o mês/ano no formato AAAA-MM (ex: 2026-07): ").strip()
            if len(entrada) == 7 and entrada[4] == "-":
                self.mes_atual = entrada
                if entrada not in self.meses:
                    self.meses[entrada] = {"fixos": [], "variaveis": []}
                    self._salvar_dados()
                print(f"Mês atual definido: {entrada}\n")
                break
            else:
                print("Formato inválido. Use AAAA-MM, ex: 2026-07.")

    def listar_meses(self):
        if not self.meses:
            print("Nenhum mês cadastrado ainda.\n")
            return
        print("\nMeses disponíveis:")
        for mes in sorted(self.meses.keys()):
            print(f"  - {mes}")
        print()

    def _garantir_mes_selecionado(self) -> bool:
        if not self.mes_atual:
            print("Nenhum mês selecionado. Selecione um mês primeiro (opção do menu).\n")
            return False
        return True

    # ---------- Gastos ----------
    def adicionar_gasto_fixo(self):
        if not self._garantir_mes_selecionado():
            return
        descricao = input("Descrição do gasto fixo (ex: Aluguel, Internet): ").strip()
        valor = self._ler_valor("Valor: R$ ")
        self.meses[self.mes_atual]["fixos"].append({"descricao": descricao, "valor": valor})
        self._salvar_dados()
        print(f"Gasto fixo '{descricao}' adicionado em {self.mes_atual}.\n")

    def adicionar_gasto_variavel(self):
        if not self._garantir_mes_selecionado():
            return
        descricao = input("Descrição do gasto variável (ex: Mercado, Lazer): ").strip()
        valor = self._ler_valor("Valor: R$ ")
        self.meses[self.mes_atual]["variaveis"].append({"descricao": descricao, "valor": valor})
        self._salvar_dados()
        print(f"Gasto variável '{descricao}' adicionado em {self.mes_atual}.\n")

    def editar_gasto(self):
        if not self._garantir_mes_selecionado():
            return

        tipo = input("Editar gasto (1) Fixo ou (2) Variável? ").strip()
        chave = "fixos" if tipo == "1" else "variaveis" if tipo == "2" else None
        if chave is None:
            print("Opção inválida.\n")
            return

        lista = self.meses[self.mes_atual][chave]
        if not lista:
            print("Nenhum gasto cadastrado nessa categoria.\n")
            return

        print("\nGastos cadastrados:")
        for i, g in enumerate(lista):
            print(f"  [{i}] {g['descricao']}: R$ {g['valor']:.2f}")

        try:
            indice = int(input("Digite o número do gasto que deseja editar: "))
            if indice < 0 or indice >= len(lista):
                print("Índice inválido.\n")
                return
        except ValueError:
            print("Entrada inválida.\n")
            return

        print("(deixe em branco para manter o valor atual)")
        nova_desc = input(f"Nova descrição [{lista[indice]['descricao']}]: ").strip()
        nova_valor = input(f"Novo valor [{lista[indice]['valor']}]: ").strip()

        if nova_desc:
            lista[indice]["descricao"] = nova_desc
        if nova_valor:
            try:
                lista[indice]["valor"] = float(nova_valor.replace(",", "."))
            except ValueError:
                print("Valor inválido, mantendo o valor anterior.")

        self._salvar_dados()
        print("Gasto atualizado com sucesso.\n")

    def excluir_gasto(self):
        if not self._garantir_mes_selecionado():
            return

        tipo = input("Excluir gasto (1) Fixo ou (2) Variável? ").strip()
        chave = "fixos" if tipo == "1" else "variaveis" if tipo == "2" else None
        if chave is None:
            print("Opção inválido.\n")
            return

        lista = self.meses[self.mes_atual][chave]
        if not lista:
            print("Nenhum gasto cadastrado nessa categoria.\n")
            return

        print("\nGastos cadastrados:")
        for i, g in enumerate(lista):
            print(f"  [{i}] {g['descricao']}: R$ {g['valor']:.2f}")

        try:
            indice = int(input("Digite o número do gasto que deseja excluir: "))
            if indice < 0 or indice >= len(lista):
                print("Índice inválido.\n")
                return
        except ValueError:
            print("Entrada inválida.\n")
            return

        removido = lista.pop(indice)
        self._salvar_dados()
        print(f"Gasto '{removido['descricao']}' removido.\n")

    # ---------- Cálculos ----------
    def renda_total(self) -> float:
        return sum(p.renda for p in self.pessoas)

    def total_gastos_fixos(self, mes: str) -> float:
        return sum(g["valor"] for g in self.meses[mes]["fixos"])

    def total_gastos_variaveis(self, mes: str) -> float:
        return sum(g["valor"] for g in self.meses[mes]["variaveis"])

    def total_gastos(self, mes: str) -> float:
        return self.total_gastos_fixos(mes) + self.total_gastos_variaveis(mes)

    def saldo(self, mes: str) -> float:
        return self.renda_total() - self.total_gastos(mes)

    def divisao_contas(self, mes: str) -> Dict[str, float]:
        total = self.total_gastos(mes)
        divisao = {}

        if self.estado_civil == "solteiro" or len(self.pessoas) == 1:
            divisao[self.pessoas[0].nome] = total
            return divisao

        if self.tipo_divisao == "igual":
            valor_por_pessoa = total / len(self.pessoas)
            for pessoa in self.pessoas:
                divisao[pessoa.nome] = valor_por_pessoa
        else:  # proporcional
            renda_total = self.renda_total()
            for pessoa in self.pessoas:
                proporcao = pessoa.renda / renda_total if renda_total > 0 else 0
                divisao[pessoa.nome] = total * proporcao

        return divisao

    # ---------- Relatório ----------
    def gerar_relatorio(self, mes: Optional[str] = None):
        mes = mes or self.mes_atual
        if not mes or mes not in self.meses:
            print("Mês inválido ou não selecionado.\n")
            return

        dados_mes = self.meses[mes]

        print("\n" + "=" * 40)
        print(f"      RELATÓRIO FINANCEIRO - {mes}")
        print("=" * 40)

        print(f"\nEstado civil: {self.estado_civil.capitalize()}")
        for p in self.pessoas:
            print(f"  - {p.nome}: renda de R$ {p.renda:.2f}")

        print(f"\nRenda total: R$ {self.renda_total():.2f}")

        print("\nGastos fixos:")
        if dados_mes["fixos"]:
            for g in dados_mes["fixos"]:
                print(f"  - {g['descricao']}: R$ {g['valor']:.2f}")
        else:
            print("  Nenhum gasto fixo cadastrado.")
        print(f"  Total: R$ {self.total_gastos_fixos(mes):.2f}")

        print("\nGastos variáveis:")
        if dados_mes["variaveis"]:
            for g in dados_mes["variaveis"]:
                print(f"  - {g['descricao']}: R$ {g['valor']:.2f}")
        else:
            print("  Nenhum gasto variável cadastrado.")
        print(f"  Total: R$ {self.total_gastos_variaveis(mes):.2f}")

        print(f"\nTotal de gastos: R$ {self.total_gastos(mes):.2f}")
        print(f"Saldo final: R$ {self.saldo(mes):.2f}")

        if len(self.pessoas) > 1:
            print(f"\nDivisão das contas ({self.tipo_divisao}):")
            for nome, valor in self.divisao_contas(mes).items():
                print(f"  - {nome} paga: R$ {valor:.2f}")

        print("=" * 40 + "\n")

    def consultar_mes(self):
        self.listar_meses()
        if not self.meses:
            return
        mes = input("Digite o mês que deseja consultar (AAAA-MM): ").strip()
        if mes in self.meses:
            self.gerar_relatorio(mes)
        else:
            print("Mês não encontrado.\n")

    # ---------- Utilitário ----------
    @staticmethod
    def _ler_valor(mensagem: str) -> float:
        while True:
            try:
                return float(input(mensagem).replace(",", "."))
            except ValueError:
                print("Valor inválido. Digite apenas números (ex: 1500.50).")