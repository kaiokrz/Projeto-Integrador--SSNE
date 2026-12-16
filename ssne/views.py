from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.messages import get_messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Escola, Setor, Aviso, Bloco, Sala
from .forms import SetorForm, AvisoForm, MensagemForm, UserCreationForm
import json

def _filtrar_avisos_usuario(request):
    if request.user.is_authenticated:
        if request.user.is_staff or request.user.is_superuser:
            return Aviso.objects.all()
        if request.user.curso:
            curso_usuario = request.user.curso
            return Aviso.objects.filter(
                Q(curso=curso_usuario) | Q(curso__isnull=True) | Q(curso='')
            ).distinct()
    return Aviso.objects.filter(Q(curso__isnull=True) | Q(curso=''))


def index(request):
    avisos = _filtrar_avisos_usuario(request)
    paginator = Paginator(avisos, 3)
    numero_da_pagina = request.GET.get('pagina') or 1
    avisos_paginados = paginator.get_page(numero_da_pagina)
    range_elided = paginator.get_elided_page_range(numero_da_pagina, on_each_side=1, on_ends=1)

    context = {
        'avisos': avisos_paginados,
        'range_elided': range_elided,
        'total_avisos': avisos.count(),
        'total_setores': Setor.objects.count(),
    }
    return render(request, "ssne/index.html", context)


def ajax_listar_avisos(request):
    avisos = _filtrar_avisos_usuario(request)
    paginator = Paginator(avisos, 3)
    numero_da_pagina = request.GET.get('pagina') or 1
    avisos_paginados = paginator.get_page(numero_da_pagina)

    dados_avisos = [
        {
            "id": aviso.id,
            "titulo": aviso.titulo,
            "conteudo": getattr(aviso, "conteudo", getattr(aviso, "descricao", "")),
        }
        for aviso in avisos_paginados
    ]

    return JsonResponse({
        "avisos": dados_avisos,
        "has_previous": avisos_paginados.has_previous(),
        "has_next": avisos_paginados.has_next(),
        "previous_page": avisos_paginados.previous_page_number() if avisos_paginados.has_previous() else None,
        "next_page": avisos_paginados.next_page_number() if avisos_paginados.has_next() else None,
        "current_page": avisos_paginados.number,
        "num_pages": paginator.num_pages,
    }, status=200)


def ajax_mensagens(request):
    lista_mensagens = [
        {"texto": str(msg), "tags": msg.tags or "info"}
        for msg in get_messages(request)
    ]
    return JsonResponse({"mensagens": lista_mensagens}, status=200)


def cadastro(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("login")
    else:
        form = UserCreationForm()
    return render(request, "registration/cadastro.html", {"form": form})


@login_required
@permission_required("ssne.add_setor")
def novo_setor(request):
    if request.method == "POST":
        form = SetorForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Setor cadastrado com sucesso!')
            return redirect("mapa")
    else:
        form = SetorForm()
    return render(request, "ssne/form_setor.html", {"form": form})


def setor_detalhe(request, id_setor):
    context = {"setor": get_object_or_404(Setor, id=id_setor)}
    return render(request, "ssne/setor_detalhe.html", context)


@login_required
@permission_required("ssne.change_setor")
def editar_setor(request, id_setor):
    setor = get_object_or_404(Setor, id=id_setor)
    if request.method == "POST":
        form = SetorForm(request.POST, instance=setor)
        if form.is_valid():
            form.save()
            messages.success(request, 'Setor editado com sucesso!')
            return redirect("setor_detalhe", id_setor=setor.id)
    else:
        form = SetorForm(instance=setor)
    return render(request, "ssne/form_setor.html", {"form": form, "is_editar": True})


@login_required
@permission_required("ssne.delete_setor")
def remover_setor(request, id_setor):
    setor = get_object_or_404(Setor, id=id_setor)
    if request.method == "POST":
        setor.delete()
        messages.success(request, 'Setor removido com sucesso!')
        return redirect("mapa")
    return render(request, "ssne/confirmar_remocao.html", {"titulo_objeto": setor.nome})


@login_required
@permission_required("ssne.add_aviso")
def criar_aviso(request):
    if request.method == "POST":
        form = AvisoForm(request.POST, request.FILES)
        if form.is_valid():
            aviso = form.save(commit=False)
            aviso.autor = request.user
            aviso.save()
            messages.success(request, 'Aviso publicado com sucesso!')
            return redirect("index")
    else:
        form = AvisoForm()
    return render(request, "ssne/criar_aviso.html", {"form": form})


@login_required
@permission_required("ssne.change_aviso")
def editar_aviso(request, id_aviso):
    aviso = get_object_or_404(Aviso, id=id_aviso)
    if request.method == "POST":
        form = AvisoForm(request.POST, request.FILES, instance=aviso)
        if form.is_valid():
            form.save()
            messages.success(request, 'Aviso editado com sucesso!')
            return redirect("index")
    else:
        form = AvisoForm(instance=aviso)
    return render(request, "ssne/editar_aviso.html", {"form": form, "is_editar": True, "aviso": aviso})


@login_required
@permission_required("ssne.delete_aviso")
def remover_aviso(request, id_aviso):
    aviso = get_object_or_404(Aviso, id=id_aviso)
    if request.method == "POST":
        aviso.delete()
        messages.success(request, 'Aviso removido com sucesso!')
        return redirect("index")
    return render(request, "ssne/remover_aviso.html", {"titulo_objeto": aviso.titulo, "aviso": aviso})


def ajax_remover_aviso(request, id_aviso):
    if not request.user.is_authenticated:
        return JsonResponse({"mensagem": "Usuário não autenticado!"}, status=401)
    if not request.user.has_perm("ssne.delete_aviso"):
        return JsonResponse({"mensagem": "Usuário não autorizado!"}, status=403)
    if request.method != "POST":
        return JsonResponse({"mensagem": "Método não permitido."}, status=405)

    aviso = get_object_or_404(Aviso, id=id_aviso)
    aviso.delete()
    messages.success(request, "Aviso removido com sucesso!")
    return JsonResponse({"mensagem": "Aviso removido com sucesso!"}, status=200)


def contato(request):
    form = MensagemForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Mensagem enviada com sucesso. Obrigado pela contribuição!")
        return redirect("contato")
    return render(request, "ssne/contato.html", {"form": form})


def ajax_contato(request):
    if request.method != "POST":
        return JsonResponse({"mensagem": "Método não permitido."}, status=405)

    form = MensagemForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, "Mensagem enviada com sucesso. Obrigado pela contribuição!")
        return JsonResponse({"mensagem": "Mensagem enviada com sucesso!"}, status=201)

    return JsonResponse({"mensagem": "Verifique os campos preenchidos.", "erros": form.errors}, status=400)


def mapa(request):
    salas = Sala.objects.all()
    sala_busca = ''
    if request.method == 'POST':
        sala_busca = request.POST.get('salabusca') 
    setores = Setor.objects.select_related("sala").all()
    salabusca = request.GET.get('salabusca', '')
    
    try:
        sala_id = int(salabusca)
    except (TypeError, ValueError):
        sala_id = None

    sala_selecionada = (
        Sala.objects.filter(pk=sala_id).first()
        if sala_id is not None else None
    )

    context = {
        "salas": salas,
        "sala_selecionada": sala_selecionada,
        "setores": setores,
        "sala_busca" : sala_busca
    }
    return render(request, "ssne/mapa.html", context)


def ajax_criar_aviso(request):
    if not request.user.is_authenticated:
        return JsonResponse({"mensagem": "Usuário não autenticado!"}, status=401)
    if not request.user.has_perm("ssne.add_aviso"):
        return JsonResponse({"mensagem": "Usuário não autorizado!"}, status=403)
    if request.method != "POST":
        return JsonResponse({"mensagem": "Método não permitido."}, status=405)

    form = AvisoForm(request.POST, request.FILES)
    if form.is_valid():
        aviso = form.save(commit=False)
        aviso.autor = request.user
        aviso.save()
        messages.success(request, "Aviso publicado com sucesso!")
        return JsonResponse({"mensagem": "Aviso publicado com sucesso!", "id": aviso.id}, status=201)

    return JsonResponse({"mensagem": "Verifique os campos do aviso.", "erros": form.errors}, status=400)


def ajax_editar_aviso(request, id_aviso):
    if not request.user.is_authenticated:
        return JsonResponse({"mensagem": "Usuário não autenticado!"}, status=401)
    if not request.user.has_perm("ssne.change_aviso"):
        return JsonResponse({"mensagem": "Usuário não autorizado!"}, status=403)
    if request.method != "POST":
        return JsonResponse({"mensagem": "Método não permitido."}, status=405)

    aviso = get_object_or_404(Aviso, id=id_aviso)
    form = AvisoForm(request.POST, request.FILES, instance=aviso)
    if form.is_valid():
        form.save()
        messages.success(request, "Aviso editado com sucesso!")
        return JsonResponse({"mensagem": "Aviso editado com sucesso!", "id": aviso.id}, status=200)

    return JsonResponse({"mensagem": "Verifique os campos do aviso.", "erros": form.errors}, status=400)