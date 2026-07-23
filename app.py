from flask import Flask, render_template, request, redirect, url_for, session
from logica_financeira import ControleFinanceiro, Pessoa

app = Flask(__name__)
app.secret_key = 'sua_chave_secreta_aqui'

controle = ControleFinanceiro()


@app.route('/')
def index():
    if not controle.pessoas:
        return redirect(url_for('perfil'))
    return redirect(url_for('gastos'))


@app.route('/perfil', methods=['GET', 'POST'])
def perfil():
    if request.method == 'POST':
        estado = request.form.get('estado_civil', '').strip()

        if not estado:
            return render_template('perfil.html', controle=controle, error='Selecione um estado civil')

        try:
            if estado == 'solteiro':
                nome = request.form.get('nome_solteiro', '').strip()
                renda_str = request.form.get('renda_solteiro', '').strip()

                if not nome:
                    return render_template('perfil.html', controle=controle, error='Digite seu nome')
                if not renda_str:
                    return render_template('perfil.html', controle=controle, error='Digite sua renda')

                renda = float(renda_str.replace(',', '.'))

                if renda <= 0:
                    return render_template('perfil.html', controle=controle, error='A renda deve ser maior que zero')

                controle.estado_civil = 'solteiro'
                controle.pessoas = [Pessoa(nome, renda)]
                controle.tipo_divisao = ''

            elif estado == 'casado':
                nome1 = request.form.get('nome1_casado', '').strip()
                renda1_str = request.form.get('renda1_casado', '').strip()
                nome2 = request.form.get('nome2_casado', '').strip()
                renda2_str = request.form.get('renda2_casado', '').strip()
                divisao = request.form.get('divisao', '').strip()

                if not nome1:
                    return render_template('perfil.html', controle=controle, error='Digite o nome da pessoa 1')
                if not renda1_str:
                    return render_template('perfil.html', controle=controle, error='Digite a renda da pessoa 1')
                if not nome2:
                    return render_template('perfil.html', controle=controle, error='Digite o nome da pessoa 2')
                if not renda2_str:
                    return render_template('perfil.html', controle=controle, error='Digite a renda da pessoa 2')
                if not divisao:
                    return render_template('perfil.html', controle=controle, error='Selecione o tipo de divisão')

                renda1 = float(renda1_str.replace(',', '.'))
                renda2 = float(renda2_str.replace(',', '.'))

                if renda1 <= 0 or renda2 <= 0:
                    return render_template('perfil.html', controle=controle, error='As rendas devem ser maiores que zero')

                if divisao not in ['igual', 'proporcional']:
                    return render_template('perfil.html', controle=controle, error='Tipo de divisão inválido')

                controle.estado_civil = 'casado'
                controle.pessoas = [Pessoa(nome1, renda1), Pessoa(nome2, renda2)]
                controle.tipo_divisao = divisao

            controle._salvar_dados()
            return redirect(url_for('gastos'))

        except ValueError:
            return render_template('perfil.html', controle=controle, error='Digite valores numéricos válidos para a renda')
        except Exception as e:
            return render_template('perfil.html', controle=controle, error=f'Erro: {str(e)}')

    return render_template('perfil.html', controle=controle)


@app.route('/gastos')
def gastos():
    if not controle.pessoas:
        return redirect(url_for('perfil'))

    mes_atual = session.get('mes_atual')
    return render_template('gastos.html', controle=controle, mes_atual=mes_atual)


@app.route('/api/selecionar-mes', methods=['POST'])
def selecionar_mes():
    try:
        data = request.json
        mes = data.get('mes')
        ano = data.get('ano')

        if not mes or not ano:
            return {'success': False, 'error': 'Selecione mês e ano'}, 400

        numero_mes = str(int(mes)).zfill(2)
        mes_formatado = f"{ano}-{numero_mes}"

        if mes_formatado not in controle.meses:
            controle.meses[mes_formatado] = {"fixos": [], "variaveis": []}
            controle._salvar_dados()

        controle.mes_atual = mes_formatado
        session['mes_atual'] = mes_formatado

        return {'success': True, 'mes': mes_formatado}
    except Exception as e:
        return {'success': False, 'error': str(e)}, 400


@app.route('/api/adicionar-gasto', methods=['POST'])
def adicionar_gasto():
    try:
        data = request.json
        mes = controle.mes_atual

        if not mes:
            return {'success': False, 'error': 'Selecione um mês'}, 400

        descricao = data.get('descricao', '').strip()
        valor_str = data.get('valor', '').strip()
        tipo = data.get('tipo', 'fixo')

        if not descricao:
            return {'success': False, 'error': 'Digite uma descrição'}, 400
        if not valor_str:
            return {'success': False, 'error': 'Digite um valor'}, 400

        valor = float(valor_str.replace(',', '.'))

        if valor <= 0:
            return {'success': False, 'error': 'O valor deve ser maior que zero'}, 400

        chave = 'fixos' if tipo == 'fixo' else 'variaveis'
        controle.meses[mes][chave].append({'descricao': descricao, 'valor': valor})
        controle._salvar_dados()

        return {'success': True}
    except ValueError:
        return {'success': False, 'error': 'Digite um valor numérico válido'}, 400
    except Exception as e:
        return {'success': False, 'error': str(e)}, 400


@app.route('/api/editar-gasto', methods=['POST'])
def editar_gasto():
    try:
        data = request.json
        mes = controle.mes_atual
        indice = int(data.get('indice'))
        tipo = data.get('tipo')
        descricao = data.get('descricao', '').strip()
        valor_str = data.get('valor', '').strip()

        if not descricao:
            return {'success': False, 'error': 'Digite uma descrição'}, 400
        if not valor_str:
            return {'success': False, 'error': 'Digite um valor'}, 400

        valor = float(valor_str.replace(',', '.'))

        if valor <= 0:
            return {'success': False, 'error': 'O valor deve ser maior que zero'}, 400

        controle.meses[mes][tipo][indice]['descricao'] = descricao
        controle.meses[mes][tipo][indice]['valor'] = valor
        controle._salvar_dados()

        return {'success': True}
    except ValueError:
        return {'success': False, 'error': 'Digite um valor numérico válido'}, 400
    except Exception as e:
        return {'success': False, 'error': str(e)}, 400


@app.route('/api/deletar-gasto', methods=['POST'])
def deletar_gasto():
    try:
        data = request.json
        mes = controle.mes_atual
        indice = int(data.get('indice'))
        tipo = data.get('tipo')

        controle.meses[mes][tipo].pop(indice)
        controle._salvar_dados()

        return {'success': True}
    except Exception as e:
        return {'success': False, 'error': str(e)}, 400


@app.route('/api/gastos')
def api_gastos():
    mes = controle.mes_atual
    if not mes or mes not in controle.meses:
        return {'fixos': [], 'variaveis': []}

    return controle.meses[mes]


@app.route('/relatorio')
def relatorio():
    if not controle.mes_atual:
        return redirect(url_for('gastos'))

    mes = controle.mes_atual
    total_gastos = controle.total_gastos(mes)

    divisao = {}

    if len(controle.pessoas) == 1:
        divisao[controle.pessoas[0].nome] = total_gastos
    else:
        if controle.tipo_divisao == 'igual':
            valor_por_pessoa = total_gastos / 2
            for pessoa in controle.pessoas:
                divisao[pessoa.nome] = valor_por_pessoa
        else:
            renda_total = controle.renda_total()
            for pessoa in controle.pessoas:
                percentual = pessoa.renda / renda_total if renda_total > 0 else 0
                divisao[pessoa.nome] = total_gastos * percentual

    dados = {
        'mes': mes,
        'estado_civil': controle.estado_civil.capitalize(),
        'pessoas': [{'nome': p.nome, 'renda': p.renda} for p in controle.pessoas],
        'renda_total': controle.renda_total(),
        'total_fixos': controle.total_gastos_fixos(mes),
        'total_variaveis': controle.total_gastos_variaveis(mes),
        'total_gastos': total_gastos,
        'saldo': controle.saldo(mes),
        'gastos_fixos': controle.meses[mes]['fixos'],
        'gastos_variaveis': controle.meses[mes]['variaveis'],
        'divisao': divisao,
        'tipo_divisao': controle.tipo_divisao.capitalize() if controle.tipo_divisao else 'N/A'
    }

    return render_template('relatorio.html', dados=dados, controle=controle)


@app.route('/historico')
def historico():
    meses = sorted(controle.meses.keys(), reverse=True)
    historico_data = []

    for mes in meses:
        total_gastos = controle.total_gastos(mes)
        saldo = controle.saldo(mes)
        historico_data.append({
            'mes': mes,
            'total_gastos': total_gastos,
            'saldo': saldo
        })

    return render_template('historico.html', historico=historico_data, controle=controle)


@app.route('/api/mes/<mes>')
def api_mes(mes):
    if mes not in controle.meses:
        return {'error': 'Mês não encontrado'}, 404

    controle.mes_atual = mes
    session['mes_atual'] = mes

    return redirect(url_for('relatorio'))


@app.route('/resetar', methods=['POST'])
def resetar():
    controle.pessoas = []
    controle.meses = {}
    controle.estado_civil = ''
    controle.tipo_divisao = ''
    controle._salvar_dados()
    session.clear()
    return redirect(url_for('perfil'))


if __name__ == '__main__':
    app.run(debug=True, port=5000)