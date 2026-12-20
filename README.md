# Pokémon HeartGold QoL Patcher

Gera localmente uma cópia de **Pokémon HeartGold USA** para Nintendo DS com **EXP All** (Exp. Share para a equipe), **evoluções por nível sem troca** e os ícones originais de **Físico**, **Especial** e **Status** na tela **Lutar**. O idioma padrão é inglês. A opção PT-BR importa a tradução de Zambrakas / PTP a partir de um arquivo fornecido por você.

## English overview

This offline Pokémon HeartGold USA patcher adds **party-wide EXP Share**, **level-up alternatives for trade evolutions**, and the original **Physical, Special and Status move category icons** to the battle move selection menu. Bring your own clean USA ROM. The game remains in English by default. Use `--pt-br` with the original PTP translation ZIP for Brazilian Portuguese.

## Como usar

Use Python 3.9 ou mais recente e a sua ROM original HeartGold USA de 128 MiB. A ROM compatível tem serial `IPKE`, CRC32 `C180A0E9` e SHA-1 `4FCDED0E2713DC03929845DE631D0932EA2B5A37`.

**Em inglês**

```sh
python patch.py "Pokemon - HeartGold Version (USA).nds"
```

**Em português**

Obtenha o [ZIP da tradução de 2016 no P.O.B.R.E.](https://romhackers.org/traducoes/portatil/nintendo-ds/pokemon-heartgold-version-ptp/). Se o botão de download da ficha retornar 404, use o [endereço corrigido do arquivo no mesmo CDN](https://cdn.romhackers.org/traducoes/%5BNDS%5D%20Pok%C3%A9mon%20-%20HeartGold%20Version%20%28U%29%20%5BT-BR%5D%20%5BT-Zambrakas%20G-PTP%5D%20%5BA-2016%5D.zip). Informe o ZIP sem extrair.

```sh
python patch.py "Pokemon - HeartGold Version (USA).nds" --pt-br "Zambrakas-PTP.zip"
```

Substitua os nomes pelos dos seus arquivos. Use `-o "Outro nome.nds"` para escolher a saída. O programa roda offline com a biblioteca padrão do Python e recusa sobrescrever arquivos existentes. O repositório contém código e documentação.

A ficha do PTP indica CRC32 `FFD28F00` para a aplicação completa do xdelta. Este programa usa a ROM USA de CRC32 `C180A0E9` e importa somente os bancos do bloco de mensagens depois de verificar os checksums. Os nomes de itens e golpes dos menus ficam em inglês. As descrições vêm do PTP. A ficha informa cerca de 90% de tradução e os nomes escritos diretamente nas falas podem seguir a terminologia do tradutor.

Para continuar uma partida, use uma **cópia do save de bateria** `.sav` com o mesmo nome da ROM gerada, na pasta de saves do emulador. Entre por **Continue** na tela inicial.

## O que muda

- **EXP All.** Participantes saudáveis recebem a EXP integral e cada reserva saudável recebe metade, com o mínimo de um ponto. Ovos e Pokémon desmaiados ficam de fora. O item Exp. Share não duplica a EXP. O jogo também concede EVs aos novos beneficiários da EXP.
- **Ícones de categoria.** O menu **Lutar** exibe os sprites originais coloridos acima dos nomes. O tipo elemental e os PP continuam nos lugares originais.
- **Evoluções por nível.** A tabela abaixo mostra as novas rotas. As trocas e as outras evoluções originais continuam disponíveis.

| Condição ao ganhar um nível | Evoluções |
|---|---|
| Nível 32 ou mais | Porygon → Porygon2 |
| Nível 37 ou mais | Kadabra → Alakazam, Machoke → Machamp, Graveler → Golem, Haunter → Gengar, Poliwhirl → Politoed |
| Nível 40 ou mais | Onix → Steelix, Scyther → Scizor, Seadra → Kingdra |
| Nível 45 ou mais | Electabuzz → Electivire, Magmar → Magmortar, Porygon2 → Porygon-Z |
| Nível 48 ou mais | Rhydon → Rhyperior, Dusclops → Dusknoir |
| Segurando King’s Rock, em qualquer horário | Slowpoke → Slowking |
| Sem item, de dia ou à noite | Clamperl → Huntail de dia, Gorebyss à noite |

Slowpoke ainda pode virar Slowbro a partir do nível 37 e Poliwhirl ainda aceita Water Stone para virar Poliwrath. História, mapas e equipes de treinadores permanecem os mesmos.

## Validação e créditos

A seleção dos ícones foi testada para os 467 golpes, os quatro botões e as posições vazias em emulação da rotina ARM. O teste visual da edição combinada ainda está pendente.

O patcher foi testado nos dois idiomas. Estas são as impressões digitais das saídas com os arquivos de entrada suportados.

| Saída | SHA-256 |
|---|---|
| Inglês | `ebd180c7ea10cdd94d000fbb9350818c2c5ce7a3d86f3e107db290cb0d4d804f` |
| PT-BR | `971ceb1db1527a623f47c8801cecb7b7091120afcaa8e0ee805b99a11f1eecf0` |

A tradução é de **Zambrakas / Projeto Tradução Pokémon**. A referência da lógica original de batalha e evolução é a descompilação **pret/pokeheartgold**. A branch **zebben/hg-engine exp-share** serviu de referência para o comportamento do compartilhamento. [Ficha PTP](https://romhackers.org/traducoes/portatil/nintendo-ds/pokemon-heartgold-version-ptp/) · [pret/pokeheartgold](https://github.com/pret/pokeheartgold) · [zebben/hg-engine](https://github.com/zebben/hg-engine/tree/exp-share)
