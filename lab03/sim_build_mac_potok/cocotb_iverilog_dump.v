module cocotb_iverilog_dump();
initial begin
    string dumpfile_path;    if ($value$plusargs("dumpfile_path=%s", dumpfile_path)) begin
        $dumpfile(dumpfile_path);
    end else begin
        $dumpfile("C:\\Users\\huber\\sprzetowe_wspomaganie\\lab03\\sim_build_mac_potok\\mac_potok.fst");
    end
    $dumpvars(0, mac_potok);
end
endmodule
