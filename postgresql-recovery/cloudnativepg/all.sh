cd "$(dirname "$0")" || exit 1
python3 run_l08.py 1 out 3 > out-1gb.log 2>&1
python3 neg.py src1 out > out-neg.log 2>&1
docker exec k3s kubectl -n l08 delete cluster src1 >/dev/null 2>&1
python3 run_l08.py 5 out 3 > out-5gb.log 2>&1
