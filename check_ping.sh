#!/bin/bash

INPUT_FILE="alumnes.txt"
OUTPUT_FILE="resultat_01.txt"

echo "Iniciant comprovació contínua. Prem [Ctrl+C] per aturar..."
echo "--------------------------------------------------------"

while true; do
    # Creem un fitxer temporal per escriure-hi les dades mentre fem el procés
    # Això evita deixar el fitxer destinació buit si algú el llegeix mentrestant
    TEMP_FILE="resultat_tmp.txt"
    > "$TEMP_FILE"
    
    # Netegem la pantalla per mostrar la informació actualitzada de manera clara
    clear
    echo "--------------------------------------------------------"
    echo "Actualitzant estat de connexió - Data: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "--------------------------------------------------------"
    printf "%-40s | %-15s | %s\n" "ALUMNE" "SERVIDOR" "ESTAT"
    echo "--------------------------------------------------------"

    while IFS= read -r linia || [[ -n "$linia" ]]; do
        # Ometem línies buides
        if [[ -z "$linia" ]]; then
            continue
        fi
        
        # Extraiem el tercer camp (separat per comes) i traiem possibles espais
        servidor=$(echo "$linia" | awk -F',' '{print $3}' | tr -d ' ')
        
        # Comprovem si s'ha extret el servidor
        if [[ -n "$servidor" ]]; then
            nom_alumne=$(echo "$linia" | awk -F',' '{print $1}')
            
            # Fem 1 ping (-c 1) amb un temps d'espera màxim de 1 segon (-W 1)
            if ping -c 1 -W 1 "$servidor" >/dev/null 2>&1; then
                echo "$linia, 1" >> "$TEMP_FILE"
                # Mostrem el resultat per pantalla amb color verd per a OK
                printf "%-40s | %-15s | \e[32mOK\e[0m (1)\n" "$nom_alumne" "$servidor"
            else
                echo "$linia, 0" >> "$TEMP_FILE"
                # Mostrem el resultat per pantalla amb color vermell per a ERROR
                printf "%-40s | %-15s | \e[31mERROR\e[0m (0)\n" "$nom_alumne" "$servidor"
            fi
        else
            echo "$linia" >> "$TEMP_FILE"
            # Si no hi ha servidor el mostrem també per precaució
            printf "%-40s | %-15s | \e[33mDESCONEGUT\e[0m\n" "$linia" "---"
        fi
    done < "$INPUT_FILE"

    echo "--------------------------------------------------------"
    echo "Arxiu $OUTPUT_FILE actualitzat."
    echo "Pròxima comprovació en 5 segons. Prem [Ctrl+C] per aturar..."

    # Sobreescrivim l'arxiu resultat de forma atòmica un cop s'han fet totes les proves
    mv -f "$TEMP_FILE" "$OUTPUT_FILE"
    
    # Podem posar una petita pausa per no col·lapsar la CPU i la xarxa, per exemple 5 segons
    sleep 5
done
