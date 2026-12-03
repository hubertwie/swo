module cocotb_iverilog_dump();
initial begin
    string dumpfile_path;    if ($value$plusargs("dumpfile_path=%s", dumpfile_path)) begin
        $dumpfile(dumpfile_path);
    end else begin
        $dumpfile("C:\\Users\\huber\\sprzetowe_wspomaganie\\lab04\\sim_build_rown\\siec_cyfry.fst");
    end
    $dumpvars(0, siec_cyfry);
end
endmodule
